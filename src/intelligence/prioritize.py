import re

from .editorial import excluded_item
from .verify import safe


def priority(x, kev):
    if (
        kev.intersection(x.cves)
        or (x.exploitation or "").lower().endswith("yes")
        or re.search(r"\b(urgent|emergency)\b", x.title, re.IGNORECASE)
    ):
        return 1
    if x.severity in ("Critical", "High", "Important") or (x.cvss or 0) >= 7:
        return 2
    if (
        x.vendor != "Azure"
        or x.cves
        or re.search(
            r"secur|patch|fix|authentication|encryption|retir|deprecat|identity",
            x.title,
            re.IGNORECASE,
        )
    ):
        return 3
    if re.search(
        r"general(?:ly)? availab|launched|migration|disaster recovery|resilien",
        x.title,
        re.IGNORECASE,
    ):
        return 4
    return 5


def shortlist(items, kev, seen):
    selected = []
    keys = set(seen)
    counts = {}
    for x in sorted(
        items, key=lambda i: (priority(i, kev), -i.published.timestamp(), i.digest())
    ):
        if not safe(x) or excluded_item(x) or keys.intersection(x.keys()):
            continue
        if priority(x, kev) == 5 and not re.search(
            r"network|storage|backup|server|kubernetes|database|[Ss][Qq][Ll]|virtual machine|firewall|monitor",
            x.title,
            re.IGNORECASE,
        ):
            continue
        if counts.get(x.vendor, 0) >= 3:
            continue
        keys.update(x.keys())
        selected.append(x)
        counts[x.vendor] = counts.get(x.vendor, 0) + 1
    return selected
