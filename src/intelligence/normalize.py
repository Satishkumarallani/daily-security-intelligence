"""Extract evidence without interpreting missing data as a negative finding."""

import hashlib
import json
import re
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime

from bs4 import BeautifulSoup
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

CVE = re.compile(r"\bCVE-\d{4}-\d{4,}\b", re.IGNORECASE)
BAD = re.compile(
    r"ignore (?:all |any )?(?:previous|prior|above)|(?:developer|system|assistant)\s*:|system prompt|instructions? (?:above|below)|api[_ -]?key|follow these instructions|disregard|\bpost (?:to|on) linkedin|[\u200b-\u200f\u202a-\u202e\u2066-\u2069]",
    re.IGNORECASE,
)


def clean(value):
    return " ".join((value or "").split())


def plain(raw):
    if "<" not in raw:
        return clean(raw)
    soup = BeautifulSoup(raw, "html.parser")
    for x in soup.select("script,style,iframe,form,noscript,template"):
        x.decompose()
    return clean(soup.get_text(" "))


def stamp(raw):
    raw = clean(raw)
    for fmt in (
        "%Y-%m-%d",
        "%b %d, %Y",
        "%B %d, %Y",
        "%m/%d/%Y",
        "%d %B %Y",
        "%d-%b-%Y",
    ):
        try:
            return datetime.strptime(raw, fmt).replace(tzinfo=UTC)
        except ValueError:
            pass
    try:
        d = datetime.fromisoformat(raw)
    except ValueError:
        d = parsedate_to_datetime(raw)
    if not d.tzinfo:
        raise ValueError("ambiguous time")
    return d.astimezone(UTC)


def fingerprint(obj):
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()


class Item(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    vendor: str
    title: str = Field(min_length=4, max_length=350)
    advisory_id: str = Field(min_length=2, max_length=100)
    url: str
    source_url: str
    published: AwareDatetime
    updated: AwareDatetime | None = None
    date_only: bool = False
    cves: list[str]
    severity: str | None = None
    cvss: float | None = Field(default=None, ge=0, le=10)
    products: str | None = None
    versions: str | None = None
    description: str
    exploitation: str | None = None
    update_available: str | None = None
    remediation: str | None = None
    impact: str | None = None

    def digest(self):
        return fingerprint(self.model_dump(mode="json"))

    def canonical(self):
        url = self.source_url.rstrip("/")
        if self.vendor == "AWS":
            return url.replace("/rss/", "/")
        if self.vendor == "Azure":
            return url.replace("/en-us/", "/")
        if self.vendor == "GCP":
            return url.replace(
                "https://cloud.google.com/", "https://docs.cloud.google.com/"
            ).replace("/index#", "#")
        return url

    def keys(self):
        return {
            self.vendor + "/id/" + self.advisory_id.lower(),
            self.vendor + "/url/" + self.canonical(),
            self.vendor + "/title/" + clean(self.title).lower(),
            *(self.vendor + "/cve/" + x for x in self.cves),
        }


def item(
    vendor,
    title,
    identifier,
    url,
    when,
    body="",
    *,
    updated=None,
    products=None,
    versions=None,
    severity=None,
    source=None,
    date_only=False,
):
    title = clean(title)
    desc = plain(body[:48000])
    full = title + " " + desc
    if BAD.search(full + " " + str(products) + str(versions)):
        raise ValueError("untrusted instructions")

    def find(pattern):
        m = re.search(pattern, desc, re.IGNORECASE)
        return clean(m[1]) if m else None

    def label(pattern):
        return find(
            r"\b(?:" + pattern + r")\s*:\s*(.{2,220}?)(?=\.(?:\s|$)|$|\s[A-Z][a-z]+:)"
        )

    score = find(
        r"\bCVSS(?: v?\d\.\d)?(?: Base)?(?: Score)?\s*:\s*(10(?:\.0)?|\d(?:\.\d)?)\b"
    )
    level = severity or find(
        r"\b(?:severity|rating)\s*:\s*(Critical|High|Important|Medium|Moderate|Low)\b"
    )
    exploit = find(
        r"(?:^|[.;]\s+)(exploitation (?:detected|observed)\s*:\s*(?:yes|no)|exploited\s*:\s*(?:yes|no))\b"
    )
    return Item(
        vendor=vendor,
        title=title,
        advisory_id=identifier,
        url=url,
        source_url=source or url,
        published=stamp(when),
        date_only=date_only,
        updated=stamp(updated) if updated else None,
        description=desc[:3600],
        cves=sorted({m.upper() for m in CVE.findall(full)}),
        severity=level.title() if level else None,
        cvss=float(score) if score else None,
        products=products or label("affected products?|products? affected"),
        versions=versions or label("affected versions?"),
        exploitation=exploit,
        update_available=label(
            "security update availability|patch available|update available"
        ),
        remediation=label(
            "recommendations?|remediation|mitigation|solution|resolution|what should I do\\?"
        ),
        impact=label("operational impact|impact"),
    )
