"""No credentials on public reads. Recheck policy before every redirect."""

import time
from email.utils import parsedate_to_datetime
from urllib.parse import urldefrag, urljoin, urlsplit

import requests
from protego import Protego

AGENT = "DailyCloudBrief"


class Unavailable(Exception):
    pass


def host(url):
    u = urlsplit(url)
    if (
        u.scheme != "https"
        or not u.hostname
        or u.netloc != u.hostname
        or any(c.isspace() or ord(c) < 32 or c in '\\<>"' for c in url)
        or len(url) > 2048
    ):
        raise ValueError("unsafe URL")
    return u.hostname


def retry_seconds(value):
    try:
        return max(1, int(value))
    except (ValueError, TypeError):
        try:
            return max(
                1, int(parsedate_to_datetime(value).timestamp() - time.time()) + 1
            )
        except (ValueError, TypeError, AttributeError, OverflowError):
            return 3


class Web:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers["User-Agent"] = AGENT + "/1.0"
        self.rules = {}
        self.after = {}
        self.cache = {}

    def _read(self, url, delay, limit, payload=None):
        domain = host(url)
        for attempt in range(3):
            wait = self.after.get(domain, 0) - time.monotonic()
            if wait > 35:
                raise Unavailable("backoff")
            if wait > 0:
                time.sleep(wait)
            self.after[domain] = time.monotonic() + delay
            try:
                with self.session.request(
                    "GET" if payload is None else "POST",
                    url,
                    json=payload,
                    allow_redirects=False,
                    timeout=(5, 12),
                    stream=True,
                ) as r:
                    if r.status_code in (429, 500, 502, 503, 504):
                        backoff = max(
                            2**attempt, retry_seconds(r.headers.get("Retry-After"))
                        )
                        self.after[domain] = max(
                            self.after[domain], time.monotonic() + backoff
                        )
                        continue
                    body = bytearray()
                    deadline = time.monotonic() + 22
                    for chunk in r.iter_content(65536):
                        body.extend(chunk)
                        if len(body) > limit or time.monotonic() > deadline:
                            raise Unavailable("size or deadline")
                    return r.status_code, r.headers, bytes(body)
            except (requests.Timeout, requests.ConnectionError):
                self.after[domain] = max(
                    self.after[domain], time.monotonic() + 2**attempt
                )
        raise Unavailable("retry limit")

    def get(self, url, domains, limit=8_000_000, cache=True, payload=None):
        original = url
        for _ in range(5):
            domain = host(url)
            if domain not in domains:
                raise Unavailable("redirect domain")
            if cache and url in self.cache:
                return self.cache[url]
            if domain not in self.rules:
                status, _, raw = self._read(
                    "https://" + domain + "/robots.txt", 1, 600000
                )
                if status not in (200, 404, 410) or (
                    status == 200 and b"<html" in raw.lower()
                ):
                    raise Unavailable("robots unavailable")
                self.rules[domain] = Protego.parse(
                    raw.decode("utf8", "replace") if status == 200 else ""
                )
            rules = self.rules[domain]
            if not rules.can_fetch(url, AGENT):
                raise Unavailable("robots denied")
            delay = max(1, rules.crawl_delay(AGENT) or 0)
            rate = rules.request_rate(AGENT)
            if rate:
                delay = max(delay, rate.seconds / rate.requests)
            status, headers, body = self._read(url, delay, limit, payload)
            if status in (301, 302, 303, 307, 308):
                if payload is not None:
                    raise Unavailable("list redirect")
                url = urljoin(url, headers["Location"])
                continue
            if status != 200 or not body:
                raise Unavailable("source unavailable")
            result = (body, url, headers.get("Content-Type", ""))
            if cache:
                self.cache[original] = result
            return result
        raise Unavailable("redirect limit")

    def page(self, url, domains):
        base, frag = urldefrag(url)
        body, final, _ = self.get(base, domains)
        return body, final + ("#" + frag if frag else "")
