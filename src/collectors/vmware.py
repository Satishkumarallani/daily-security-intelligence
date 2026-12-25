"""Read-only public list request used by Broadcom's VMware Cloud Foundation page."""

import json
import re

from ..intelligence.normalize import item
from ..net import Unavailable

URL = "https://support.broadcom.com/web/ecx/security-advisory/-/securityadvisory/getSecurityAdvisoryList"
QUERY = {
    "pageNumber": 0,
    "pageSize": 20,
    "searchVal": "",
    "segment": "VC",
    "sortInfo": {"column": "", "order": ""},
}


def parse(raw):
    data = json.loads(raw)
    result = []
    if data["success"] is not True:
        raise Unavailable("portal error")
    for row in data["data"]["list"]:
        try:
            key = re.match(r"VMSA-\d{4}-\d+", row["title"])[0]
            if not row["notificationUrl"].endswith("/" + str(row["notificationId"])):
                continue
            products = row.get("supportProducts", "")
            result.append(
                item(
                    "VMware",
                    row["title"],
                    key,
                    row["notificationUrl"],
                    row["published"],
                    (row.get("affectedCve") or "")
                    + " "
                    + (row.get("workAround") or ""),
                    date_only=True,
                    updated=(row.get("updated") or "")[:10],
                    severity=row.get("severity"),
                    products=products if products and "..." not in products else None,
                )
            )
        except (KeyError, ValueError, TypeError):
            continue
    if not result:
        raise Unavailable("no VMware entries")
    return result
