"""Read-only OIDC account check. Never return or log credentials or profile data."""

import os
import re
import secrets
import sys

import requests


def verify(token, member, expected):
    if not re.fullmatch(r"[!-~]{10,8192}", token) or not re.fullmatch(
        r"[a-zA-Z0-9_-]{2,128}", member
    ):
        return "Missing or malformed LinkedIn secrets"
    if not expected.strip():
        return "Expected profile name is required"
    try:
        result = requests.get(
            "https://api.linkedin.com/v2/userinfo",
            headers={"Authorization": "Bearer " + token, "Accept": "application/json"},
            timeout=(5, 15),
            allow_redirects=False,
        )
        if result.status_code != 200:
            return f"LinkedIn identity request failed with HTTP {result.status_code}"
        data = result.json()
        if not isinstance(data, dict):
            return "Invalid LinkedIn identity response"
        sub = data.get("sub")
        if not isinstance(sub, str) or not secrets.compare_digest(
            sub.encode(), member.encode()
        ):
            return "The saved member ID does not match the access token"
        name = data.get("name") or " ".join(
            [data.get("given_name", ""), data.get("family_name", "")]
        )
        if not isinstance(name, str) or "".join(name.casefold().split()) != "".join(
            expected.casefold().split()
        ):
            return "LinkedIn profile name mismatch"
    except (requests.RequestException, ValueError, TypeError):
        return "LinkedIn identity unavailable"
    return None


def main():
    error = verify(
        os.getenv("LINKEDIN_ACCESS_TOKEN", ""),
        os.getenv("LINKEDIN_PERSON_ID", ""),
        os.getenv("EXPECTED_LINKEDIN_NAME", ""),
    )
    if error:
        print("::error::" + error)
        return 1
    print(
        "::notice::LinkedIn matched the saved member ID and expected profile name. Read-only check passed."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
