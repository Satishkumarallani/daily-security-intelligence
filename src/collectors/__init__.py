import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import timedelta

from ..intelligence.normalize import CVE, stamp
from ..net import Unavailable, Web, host
from . import nutanix, vmware
from .feeds import parse_feed

URLS = {
    "Windows": "https://api.msrc.microsoft.com/update-guide/rss",
    "Azure": "https://www.microsoft.com/releasecommunications/api/v2/Azure/rss",
    "AWS": "https://aws.amazon.com/security/security-bulletins/rss/feed/",
    "GCP": "https://docs.cloud.google.com/feeds/google-cloud-security-bulletins.xml",
    "VMware": vmware.URL,
    "Nutanix": nutanix.URL,
}
KEV = "https://raw.githubusercontent.com/cisagov/kev-data/develop/known_exploited_vulnerabilities.json"


def collect_one(vendor, web):
    url = URLS[vendor]
    raw, _, _ = web.get(
        url, {host(url)}, payload=vmware.QUERY if vendor == "VMware" else None
    )
    if vendor == "VMware":
        return vmware.parse(raw)
    if vendor == "Nutanix":
        return nutanix.parse(raw)
    return parse_feed(vendor, raw)


def known(web, now):
    data = json.loads(web.get(KEV, {host(KEV)})[0])
    if not timedelta(0) <= now - stamp(data["dateReleased"]) <= timedelta(days=14):
        raise Unavailable("stale catalog")
    return {r["cveID"] for r in data["vulnerabilities"] if CVE.fullmatch(r["cveID"])}


def collect(now, hours, kev=True, vendors=None, reader=collect_one):
    records, stats, webs = [], {}, {}
    with ThreadPoolExecutor(7) as pool:
        jobs = {}
        for name in URLS if vendors is None else vendors:
            webs[name] = Web()
            jobs[pool.submit(reader, name, webs[name])] = name
        if kev:
            jobs[pool.submit(known, Web(), now)] = "KEV"
        exploited = set()
        for job in as_completed(jobs):
            name = jobs[job]
            try:
                result = job.result()
                if name == "KEV":
                    exploited = result
                else:
                    records.extend(x for x in result if fresh(x, now, hours))
                stats[name] = len(result)
            except Exception as exc:
                stats[name] = type(exc).__name__
    return records, exploited, stats, webs


def fresh(x, now, hours):
    return timedelta(0) <= now - x.published <= timedelta(hours=hours) and (
        not x.updated or x.published <= x.updated <= now
    )
