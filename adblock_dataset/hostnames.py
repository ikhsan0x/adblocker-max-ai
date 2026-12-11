"""Hostname normalisation and grouping helpers (no network access)."""

from __future__ import annotations

import ipaddress
import re
from urllib.parse import urlsplit

# Small built-in list of multi-label public suffixes that matter for the
# regions we care about first (Indonesia) plus common global ones. It is not
# the full Public Suffix List; it only needs to be good enough to group
# subdomains of one site into one split group.
MULTI_LABEL_SUFFIXES = frozenset(
    {
        # Indonesia
        "co.id", "ac.id", "go.id", "or.id", "web.id", "my.id", "biz.id",
        "sch.id", "net.id", "mil.id", "desa.id", "ponpes.id",
        # Common elsewhere
        "co.uk", "org.uk", "ac.uk", "gov.uk", "com.au", "net.au", "org.au",
        "co.jp", "ne.jp", "com.br", "com.cn", "com.my", "com.sg", "com.ph",
        "com.vn", "co.th", "in.th", "co.in", "co.kr", "com.tw", "com.hk",
        "co.nz", "co.za", "com.mx", "com.tr", "com.ar",
    }
)

_LABEL_RE = re.compile(r"^(?!-)[a-z0-9-]{1,63}(?<!-)$")


def hostname_only(value: str) -> str | None:
    """Return the lower-cased hostname of a URL or bare host, or None.

    Query strings, paths, ports, user info and fragments are dropped. This is
    the helper from the dataset guide, extended to reject values that are not
    valid DNS hostnames.
    """
    if not value or not isinstance(value, str):
        return None
    value = value.strip()
    if not value:
        return None
    try:
        parsed = urlsplit(value if "://" in value else "//" + value)
        host = parsed.hostname
    except ValueError:
        return None
    if not host:
        return None
    host = host.lower().rstrip(".")
    try:
        host = host.encode("idna").decode("ascii")
    except UnicodeError:
        return None
    return host if is_valid_hostname(host) else None


def is_valid_hostname(host: str) -> bool:
    """True for a syntactically valid DNS name with at least two labels."""
    if not host or len(host) > 253 or host != host.lower():
        return False
    if is_ip_address(host):
        return False
    labels = host.split(".")
    if len(labels) < 2:
        return False
    if not all(_LABEL_RE.match(label) for label in labels):
        return False
    # The top-level label must not be all digits.
    return not labels[-1].isdigit()


def is_ip_address(value: str) -> bool:
    try:
        ipaddress.ip_address(value)
        return True
    except ValueError:
        return False


def registrable_domain(host: str) -> str:
    """Approximate eTLD+1 for grouping (e.g. ``a.b.example.co.id`` -> ``example.co.id``)."""
    labels = host.split(".")
    if len(labels) <= 2:
        return host
    last_two = ".".join(labels[-2:])
    if last_two in MULTI_LABEL_SUFFIXES:
        return ".".join(labels[-3:])
    return last_two


def strip_url(value: str) -> str | None:
    """Reduce a URL to ``scheme://host/path`` with no query, fragment or credentials.

    Used only for provenance fields such as ``source_url``; the dataset keeps
    hostnames separate from full URLs.
    """
    try:
        parsed = urlsplit(value)
    except ValueError:
        return None
    host = parsed.hostname
    if not host or parsed.scheme not in {"http", "https"}:
        return None
    path = parsed.path or "/"
    return f"{parsed.scheme}://{host.lower()}{path}"
