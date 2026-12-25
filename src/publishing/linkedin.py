"""Member Posts API and local three-legged authorization helper."""

import json
import os
import re
import secrets
import sys
from getpass import getpass
from urllib.parse import parse_qs, unquote, urlencode, urlsplit

import requests

from ..net import retry_seconds
from . import check_linkedin


class PublicationError(Exception):
    def __init__(self, category, ambiguous=False):
        self.category = category
        self.ambiguous = ambiguous
        super().__init__(category)


def escape(text):
    # Reserved characters in LinkedIn's little text format.
    return re.sub(r"([\\|{}@\[\]()<>*~_])", r"\\\1", text)


def publish(text):
    token = os.getenv("LINKEDIN_ACCESS_TOKEN")
    member = os.getenv("LINKEDIN_PERSON_ID", "")
    version = os.getenv("LINKEDIN_VERSION") or "202611"
    if not token or not re.fullmatch(r"[A-Za-z0-9_-]{2,128}", member):
        raise PublicationError("credentials_missing")
    if not re.fullmatch(r"20\d{2}(?:0[1-9]|1[0-2])", version):
        raise PublicationError("version")
    expected = os.getenv("EXPECTED_LINKEDIN_NAME", "")
    if expected or os.getenv("GITHUB_ACTIONS"):
        failure = check_linkedin.verify(token, member, expected)
        if failure:
            raise PublicationError("identity_check_failed")
    body = escape(text)
    if len(body.encode("utf-16-le")) // 2 > 3000:
        raise PublicationError("length")
    payload = {
        "author": "urn:li:person:" + member,
        "commentary": body,
        "visibility": "PUBLIC",
        "distribution": {
            "feedDistribution": "MAIN_FEED",
            "targetEntities": [],
            "thirdPartyDistributionChannels": [],
        },
        "lifecycleState": "PUBLISHED",
        "isReshareDisabledByAuthor": False,
    }
    headers = {
        "Authorization": "Bearer " + token,
        "LinkedIn-Version": version,
        "X-Restli-Protocol-Version": "2.0.0",
    }
    try:
        r = requests.post(
            "https://api.linkedin.com/rest/posts",
            headers=headers,
            json=payload,
            timeout=(5, 25),
            allow_redirects=False,
        )
    except requests.RequestException:
        raise PublicationError("transport", True) from None
    urn = unquote(r.headers.get("x-restli-id", ""))
    if r.status_code == 201 and re.fullmatch(r"urn:li:(?:share|ugcPost):\d+", urn):
        return "https://www.linkedin.com/feed/update/" + urn + "/"
    if r.status_code == 429:
        raise PublicationError(
            "rate_limit_wait_seconds_"
            + str(retry_seconds(r.headers.get("Retry-After")))
        )
    if r.status_code in (401, 403):
        raise PublicationError("authorization")
    if r.status_code in (400, 404, 410, 426):
        raise PublicationError("rejected_" + str(r.status_code))
    raise PublicationError("unconfirmed_" + str(r.status_code), True)


def authorize(refresh=False):
    from dotenv import load_dotenv

    load_dotenv()
    client = os.environ["LINKEDIN_CLIENT_ID"]
    form = dict(client_id=client, client_secret=os.environ["LINKEDIN_CLIENT_SECRET"])
    if refresh:
        form.update(
            grant_type="refresh_token",
            refresh_token=os.environ["LINKEDIN_REFRESH_TOKEN"],
        )
    else:
        redirect = os.environ["LINKEDIN_REDIRECT_URI"]
        u = urlsplit(redirect)
        if (
            u.query
            or u.fragment
            or not (
                u.scheme == "https"
                or (u.scheme == "http" and u.hostname in ("127.0.0.1", "localhost"))
            )
        ):
            raise ValueError()
        state = secrets.token_urlsafe(32)
        print(
            "Open this URL privately and approve access. Copy the full redirected URL even if the local page cannot load."
        )
        print(
            "https://www.linkedin.com/oauth/v2/authorization?"
            + urlencode(
                dict(
                    response_type="code",
                    client_id=client,
                    redirect_uri=redirect,
                    state=state,
                    scope="openid profile w_member_social",
                )
            )
        )
        callback = urlsplit(getpass("Redirected URL (hidden) "))
        params = parse_qs(callback.query, strict_parsing=True)
        if (
            callback._replace(query="") != u
            or len(params["state"]) != 1
            or not secrets.compare_digest(state, params["state"][0])
            or len(params["code"]) != 1
        ):
            raise ValueError()
        form.update(
            grant_type="authorization_code",
            code=params["code"][0],
            redirect_uri=redirect,
        )
    r = requests.post(
        "https://www.linkedin.com/oauth/v2/accessToken",
        data=form,
        timeout=20,
        allow_redirects=False,
    )
    if r.status_code != 200:
        raise ValueError()
    data = r.json()
    user = requests.get(
        "https://api.linkedin.com/v2/userinfo",
        headers={"Authorization": "Bearer " + data["access_token"]},
        timeout=15,
        allow_redirects=False,
    )
    if user.status_code != 200:
        raise ValueError()
    data["person_id"] = user.json()["sub"]
    path = ".linkedin-" + secrets.token_hex(4) + ".json"
    with os.fdopen(
        os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w"
    ) as f:
        json.dump(data, f)
    print("Saved private token response and person_id to", path)


if __name__ == "__main__":
    try:
        authorize("--refresh" in sys.argv)
    except Exception:
        sys.exit(
            "Authorization failed. Check scopes, callback, entitlement and credentials."
        )
