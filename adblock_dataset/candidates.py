"""Turn downloaded filter lists and DNS blocklists into *candidate* records.

Every record produced here is unlabelled (``label`` null, ``gambling_ad``
null, ``label_status`` unverified, ``label_evidence`` filter_candidate). A
domain on a blocklist tells us where to look, not what a banner contains.

This module never opens a network connection and never resolves or visits a
candidate domain.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any, Iterable, Iterator

from .hostnames import hostname_only, is_ip_address, registrable_domain

_ADBLOCK_HOST_RE = re.compile(r"^\|\|([^/^$|*]+)\^(?:\$(.*))?$")
_DNSMASQ_RE = re.compile(r"^(?:local|server|address)=/([^/]+)/")
_HOSTS_SINK_IPS = {"0.0.0.0", "127.0.0.1", "::", "::1", "0", "::0"}


def parse_list_line(line: str) -> str | None:
    """Return the hostname a single list line blocks, or None.

    Supports plain domain lists, ``*.domain`` wildcard lists, hosts files,
    dnsmasq lines and domain-only Adblock Plus rules (``||host^``). Cosmetic
    rules, exceptions, regex rules and rules with paths are skipped because
    they do not name a whole host.
    """
    line = line.strip()
    if not line or line[0] in "#![":
        return None
    if line.startswith("@@") or "##" in line or "#@#" in line or "#?#" in line:
        return None

    m = _ADBLOCK_HOST_RE.match(line)
    if m:
        options = m.group(2) or ""
        # Rules limited to some page domains do not block the host everywhere.
        if "domain=" in options or "denyallow=" in options:
            return None
        return hostname_only(m.group(1))

    m = _DNSMASQ_RE.match(line)
    if m:
        return hostname_only(m.group(1))

    # Strip trailing inline comments.
    line = line.split(" #", 1)[0].split("\t#", 1)[0].strip()
    parts = line.split()
    if len(parts) >= 2 and (parts[0] in _HOSTS_SINK_IPS or is_ip_address(parts[0])):
        return hostname_only(parts[1])
    if len(parts) != 1:
        return None
    token = parts[0]
    if token.startswith("*."):
        token = token[2:]
    if any(ch in token for ch in "/|^$*"):
        return None
    return hostname_only(token)


def iter_hostnames(lines: Iterable[str]) -> Iterator[str]:
    seen: set[str] = set()
    for line in lines:
        host = parse_list_line(line)
        if host and host not in seen:
            seen.add(host)
            yield host


def sample_id_for(source_name: str, host: str) -> str:
    digest = hashlib.sha256(f"{source_name}|{host}".encode()).hexdigest()[:16]
    return f"cand-{_slug(source_name)}-{digest}"


def _slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")[:40] or "source"


def candidate_record(
    host: str,
    *,
    source: dict[str, Any],
    sha256: str,
    collected_at: str,
) -> dict[str, Any]:
    """Build one unlabelled candidate record for ``host``."""
    return {
        "sample_id": sample_id_for(source["name"], host),
        "source_name": source["name"],
        "source_url": source["repo_url"],
        "source_version": source["commit"],
        "collected_at": collected_at,
        "asset_path": None,
        "page_text": "",
        "hostname": host,
        # A domain on a gambling category list is a gambling *site*
        # candidate; whether it serves ads is unknown.
        "ad_candidate": source.get("ad_candidate"),
        "gambling_ad": None,
        "label_status": "unverified",
        "label_evidence": "filter_candidate",
        "bbox": None,
        "split_group": f"domain:{registrable_domain(host)}",
        "license": source["license"],
        "notes": _notes(source),
        "label": None,
        "content_type": "unknown",
        "source_kind": source["kind"],
        "source_sha256": sha256,
        "transforms": ["hostname_only", "dedupe"],
    }


def _notes(source: dict[str, Any]) -> str:
    note = f"candidate from category '{source.get('category', 'unknown')}'"
    if source.get("region"):
        note += f"; list maintained for region {source['region']}"
    return note + "; not a label"


def import_candidates(
    path: Path,
    *,
    source: dict[str, Any],
    sha256: str,
    collected_at: str,
    limit: int | None = None,
    tld: str | None = None,
) -> Iterator[dict[str, Any]]:
    """Yield candidate records from a local list file (no network).

    ``tld`` keeps only hostnames under that top-level domain, for example
    ``"id"`` for Indonesian country-code domains (``*.id``, ``*.co.id``).
    ``limit`` counts records after that filter.
    """
    suffix = None
    if tld:
        suffix = "." + tld.strip().strip(".").lower()
    count = 0
    with open(path, encoding="utf-8", errors="replace") as fh:
        for host in iter_hostnames(fh):
            if suffix and not host.endswith(suffix):
                continue
            if limit is not None and count >= limit:
                break
            rec = candidate_record(host, source=source, sha256=sha256, collected_at=collected_at)
            if suffix:
                rec["transforms"].append(f"tld_filter:{suffix[1:]}")
            count += 1
            yield rec


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()
