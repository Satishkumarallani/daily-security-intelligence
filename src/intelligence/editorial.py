"""Publication exclusions apply to public evidence and the finished copy."""

import re
from html import unescape
from unicodedata import normalize
from urllib.parse import unquote

# Keep the US government agency CISA distinct from a certification.
EXCLUDED = (
    "informationsystemsauditandcontrolassociation",
    "informationsystemsauditandcontrolfoundation",
    "informationtechnologygovernanceinstitute",
    "certifiedinformationsystemsauditor",
    "certifiedinformationsecuritymanager",
    "whenacriticalvulnerabilitylands",
    "harnessingaiforpatchprioritization",
)
BRANDS = re.compile(
    r"(?<![a-z0-9])(?:isaca|i[\W_]*s[\W_]*a[\W_]*c[\W_]*a\b|"
    r"(?:cobit|crisc|cism|cgeit|cdpse|cisa\s+certifi\w*)\b)",
    re.I,
)


def excluded(text: str) -> bool:
    value = normalize("NFKC", unescape(unquote(text))).casefold()
    compact = re.sub(r"[^a-z0-9]", "", value.replace("&", "and"))
    return bool(BRANDS.search(value)) or any(term in compact for term in EXCLUDED)


def excluded_item(item) -> bool:
    # Inspect all source text, even when the model omits the description.
    return any(
        excluded(value)
        for value in item.model_dump().values()
        if isinstance(value, str)
    )
