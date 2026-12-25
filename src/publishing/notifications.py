"""Daily status messages. Gmail is the only configured delivery channel."""

from .gmail import send

SUCCESS = "Daily Cybersecurity Intelligence - Published Successfully"
FAIL = "Daily Cybersecurity Intelligence - Publication Failed"
SKIP = "Daily Cybersecurity Intelligence - Publication Skipped"


def notification(day, state):
    status = state["status"]
    if status == "PUBLISHED":
        return SUCCESS, (
            f"Publication date (Central) {day}\nConfirmed at {state['confirmed']}\nStatus {status}\n"
            f"LinkedIn post {state['link']}\nAdvisories analyzed {len(state['items'])}\n\nTopics\n"
            + (
                state["post"]
                if state.get("educational")
                else "\n".join(i["title"] for i in state["used"])
            )
        )
    if status == "SKIP_PUBLICATION":
        return (
            SKIP,
            f"{day} Central • {status}\nThe daily publishing window closed.\n{state.get('stats', {})}",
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


def alert(day, stage, category):
    send(*notification(day, dict(status="ERROR", stage=stage, error=category)))
