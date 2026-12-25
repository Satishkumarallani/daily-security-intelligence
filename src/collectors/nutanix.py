"""Public guest list data, linked by Nutanix Trust. Never scrape the PDF host."""

import json

from ..intelligence.normalize import item
from ..net import Unavailable

LIST = "https://portal.nutanix.com/page/documents/security-advisories/list"
URL = "https://portal.nutanix.com/api/v1/pages/securityAdvisories"


def parse(raw):
    data = json.loads(raw)
    if data["id"] != "securityAdvisories":
        raise Unavailable("list changed")
    records = []
    for row in data["content"]["body"]:
        try:
            number = row["advisoryNumber"]
            if row["title"] != "Security Advisory #" + number:
                continue
            records.append(
                item(
                    "Nutanix",
                    row["title"] + " — " + row["summary"],
                    number,
                    LIST,
                    row["date"],
                    row["summary"],
                    severity=row.get("criticality"),
                    versions=row.get("affectedVersions"),
                    source=row["href"],
                    date_only=True,
                )
            )
        except (KeyError, ValueError, TypeError):
            continue
    if not records:
        raise Unavailable("no guest records")
    return records
