import re

from bs4 import BeautifulSoup
from defusedxml import ElementTree

from ..intelligence.normalize import item, plain
from ..net import Unavailable


def parse_feed(vendor, raw):
    tree = ElementTree.fromstring(raw, forbid_dtd=True)
    rows = tree.findall("./{*}channel/{*}item") or tree.findall("./{*}entry")
    result = []
    for row in rows[:10000]:

        def field(k, row=row):
            return (row.findtext("{*}" + k) or "").strip()

        try:
            title = field("title")
            link = field("link") or row.find("{*}link").get("href", "")
            body = field("description") or field("content")
            published = field("pubDate") or field("published")
            key = field("guid")
            extra = {}
            if vendor == "Windows":
                if not re.search(
                    r"\b(windows|hyper-v|active directory|remote desktop|win32k|SMB|kerberos|netlogon|NTFS|ReFS|BitLocker|WinRM)\b",
                    title + " " + body,
                    re.IGNORECASE,
                ):
                    continue
                if not title.lower().startswith(key.lower() + " "):
                    continue
            elif vendor == "AWS":
                key = re.search(
                    r"Bulletin ID:\s*(\d{4}-\d+-AWS)", plain(body), re.IGNORECASE
                )[1].upper()
            elif vendor == "GCP":
                key = title
                published = re.search(r"Published:\s*(\d{4}-\d\d-\d\d)", plain(body))[1]
                extra["date_only"] = True
                s = BeautifulSoup(body, "html.parser")
                level = s.find(
                    "td",
                    string=re.compile(
                        r"^\s*(?:Critical|High|Medium|Low)\s*$", re.IGNORECASE
                    ),
                )
                if level:
                    extra["severity"] = level.get_text(strip=True)
                first = s.select_one("td p")
                if first:
                    body = (
                        first.get_text(" ", strip=True)
                        + " "
                        + plain(body).split(plain(str(first)), 1)[-1]
                    )
            result.append(
                item(
                    vendor,
                    title,
                    key,
                    link,
                    published,
                    body,
                    updated=field("updated"),
                    **extra,
                )
            )
        except (ValueError, OverflowError, AttributeError, TypeError, IndexError):
            continue
    if not rows or (not result and vendor != "Windows"):
        raise Unavailable("unrecognized feed")
    return result
