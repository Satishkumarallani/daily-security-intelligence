"""Compare every normalized field with a new publisher snapshot before rendering."""

import re
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

from ..collectors import collect, fresh, nutanix
from ..net import host
from .normalize import BAD, CVE, clean

HOSTS = {
    "Windows": {"msrc.microsoft.com"},
    "Azure": {"azure.microsoft.com"},
    "AWS": {"aws.amazon.com"},
    "GCP": {"docs.cloud.google.com", "cloud.google.com"},
    "VMware": {"support.broadcom.com"},
    "Nutanix": {"portal.nutanix.com"},
}


def bound(x, url):
    k = x.advisory_id
    u = urlsplit(url)
    if host(url) not in HOSTS[x.vendor]:
        return False
    if x.vendor == "Windows":
        return bool(
            (CVE.fullmatch(k) or re.fullmatch(r"ADV\d{6}", k))
            and url == "https://msrc.microsoft.com/update-guide/vulnerability/" + k
            and x.title.startswith(k + " ")
        )
    if x.vendor == "Azure":
        return bool(
            k.isdigit()
            and re.fullmatch(
                r"https://azure.microsoft.com/(?:en-us/)?updates/?\?id=" + k, url
            )
        )
    if x.vendor == "AWS":
        return bool(
            re.fullmatch(r"\d{4}-\d+-AWS", k)
            and re.fullmatch(
                r"https://aws.amazon.com/security/security-bulletins/(?:rss/)?"
                + k.lower()
                + r"/?",
                url,
            )
        )
    if x.vendor == "GCP":
        return bool(
            re.fullmatch(r"GCP-\d{4}-\d+", k)
            and u.fragment == k.lower()
            and u.path.rstrip("/") in ("/support/bulletins", "/support/bulletins/index")
            and not u.query
        )
    if x.vendor == "VMware":
        return bool(
            re.fullmatch(r"VMSA-\d{4}-\d+", k)
            and x.title.startswith(k)
            and re.fullmatch(
                r"https://support.broadcom.com/web/ecx/support-content-notification/-/external/content/SecurityAdvisories/\d+/\d+",
                url,
            )
        )
    return (
        url == nutanix.LIST
        and k.isdigit()
        and x.source_url
        == "https://download.nutanix.com/alerts/Security_Advisory_" + k + ".pdf"
    )


def safe(x):
    try:
        return bool(
            bound(x, x.url)
            and not BAD.search(x.title + " " + x.description)
            and not re.search(
                r"https?://|www\.|@|[<>]|\bCVE-(?!\d{4}-\d{4,}\b)",
                x.title,
                re.IGNORECASE,
            )
            and (x.vendor != "Windows" or x.advisory_id in x.title)
            and (x.vendor != "GCP" or len(x.description) > 30)
            and (
                not re.search(r"\bCVE\b", x.title + " " + x.description, re.IGNORECASE)
                or x.cves
            )
        )
    except (KeyError, ValueError):
        return False


def reachable(x, web):
    raw, final = web.page(x.url, HOSTS[x.vendor])
    if not bound(x, final):
        return False
    soup = BeautifulSoup(raw, "html.parser")
    visible = clean(soup.get_text(" ", strip=True))
    if re.search(
        r"access denied|page not found|verify you are human|captcha|sign in to continue",
        visible[:450],
        re.IGNORECASE,
    ):
        return False
    if x.vendor == "GCP":
        anchor = soup.find(id=x.advisory_id.lower())
        if not anchor:
            return False
        table = anchor.find_next("table")
        return bool(table and all(k in table.get_text() for k in x.cves))
    if x.vendor in ("VMware", "AWS"):
        return x.advisory_id.lower() in visible.lower() and all(
            k in visible.upper() for k in x.cves
        )
    # These pages hydrate via JS. Evidence comes from the exact fresh feed/list
    # entry, including its source link and ID. A shell alone never supplies facts.
    marker = {
        "Windows": "security update guide",
        "Azure": "azure updates",
        "Nutanix": "nutanix support",
    }[x.vendor]
    return marker in visible.lower()


def recheck(items, now, hours):
    rows, _, stats, webs = collect(now, hours, False, {x.vendor for x in items})
    fingerprints = {x.digest() for x in rows}
    out = []
    for x in items:
        if not safe(x) or not fresh(x, now, hours) or x.digest() not in fingerprints:
            continue
        try:
            if reachable(x, webs[x.vendor]):
                out.append(x)
        except Exception as err:
            stats[x.vendor] = type(err).__name__
    return out, stats
