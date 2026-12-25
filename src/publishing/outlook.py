import os
import re
import time
from urllib.parse import quote

import requests

from ..net import retry_seconds

SUCCESS = "Daily Cybersecurity Intelligence - Published Successfully"
FAIL = "Daily Cybersecurity Intelligence - Publication Failed"
SKIP = "Daily Cybersecurity Intelligence - Publication Skipped"


def notification(day, state):
    status = state["status"]
    if status == "PUBLISHED":
        return SUCCESS, (
            f"Publication date (Central) {day}\nConfirmed at {state['confirmed']}\nStatus {status}\n"
            f"LinkedIn post {state['link']}\nAdvisories analyzed {len(state['items'])}\n\nTopics\n"
            + "\n".join(i["title"] for i in state["used"])
        )
    if status == "SKIP_PUBLICATION":
        return (
            SKIP,
            f"{day} Central • {status}\nNo eligible verified developments remained. Review source availability and filters.\n{state.get('stats', {})}",
        )
    action = "Check LinkedIn activity and reconcile manually. Do not retry or repost without confirmation."
    if status == "MANUAL":
        action = (
            "Check profile activity first. If absent, review the following draft and publish manually once.\n\n"
            + state["post"]
        )
    if status == "ERROR":
        action = "Check the workflow and credentials. A later poll can retry the failed stage."
    return (
        FAIL,
        f"{day} Central\nStatus {status}\nStage {state.get('stage', 'publish')}\nCategory {state['error']}\n{action}",
    )


def send(subject, body):
    tenant = os.environ["GRAPH_TENANT_ID"]
    if not re.fullmatch(r"[a-zA-Z0-9.-]+", tenant):
        raise ValueError("tenant")
    sender = quote(os.environ["GRAPH_SENDER"], safe="")
    recipient = os.environ["NOTIFY_TO"]
    if not re.fullmatch(r"[^@\s]+@[^@\s]+", recipient):
        raise ValueError("recipient")
    url = f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token"
    form = dict(
        client_id=os.environ["GRAPH_CLIENT_ID"],
        client_secret=os.environ["GRAPH_CLIENT_SECRET"],
        grant_type="client_credentials",
        scope="https://graph.microsoft.com/.default",
    )
    token = requests.post(url, data=form, timeout=15, allow_redirects=False)
    if token.status_code != 200:
        raise RuntimeError("graph authorization")
    headers = {"Authorization": "Bearer " + token.json()["access_token"]}
    data = {
        "message": {
            "subject": subject,
            "body": {"contentType": "Text", "content": body},
            "toRecipients": [{"emailAddress": {"address": recipient}}],
        },
        "saveToSentItems": True,
    }
    for attempt in range(2):
        r = requests.post(
            f"https://graph.microsoft.com/v1.0/users/{sender}/sendMail",
            headers=headers,
            json=data,
            timeout=20,
            allow_redirects=False,
        )
        if r.status_code == 202:
            return
        wait = retry_seconds(r.headers.get("Retry-After"))
        if r.status_code != 429 or attempt or wait > 30:
            break
        time.sleep(wait)
    raise RuntimeError("Graph did not accept mail")


def alert(day, stage, category):
    send(*notification(day, dict(status="ERROR", stage=stage, error=category)))
