"""Download pinned filter-list files for the candidate pool.

Safety limits, following the dataset guide:

* only ``https://raw.githubusercontent.com`` is contacted;
* every URL must name a full 40-character commit, so downloads are
  reproducible and pinned to a reviewed version;
* redirects are refused, size is capped and a SHA-256 is recorded;
* candidate domains inside the files are never contacted.
"""

from __future__ import annotations

import datetime as _dt
import hashlib
import json
import re
import urllib.request
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

ALLOWED_HOSTS = frozenset({"raw.githubusercontent.com"})
MAX_BYTES = 64 * 1024 * 1024
_COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")


class FetchError(RuntimeError):
    pass


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: D401
        raise FetchError(f"refusing to follow redirect ({code}) to another location")


def raw_url(source: dict[str, Any]) -> str:
    commit = source.get("commit", "")
    if not _COMMIT_RE.match(commit):
        raise FetchError(f"{source.get('name')}: commit must be a full 40-character SHA")
    return f"https://raw.githubusercontent.com/{source['repo']}/{commit}/{source['path']}"


def check_url(url: str) -> None:
    parts = urlsplit(url)
    if parts.scheme != "https" or parts.hostname not in ALLOWED_HOSTS:
        raise FetchError(f"host not allowed: {parts.hostname}")
    if parts.query or parts.fragment:
        raise FetchError("URL must not carry a query or fragment")


def load_sources(path: Path) -> list[dict[str, Any]]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return data["sources"]


def download(source: dict[str, Any], out_dir: Path, *, opener=None, max_bytes: int = MAX_BYTES) -> dict[str, Any]:
    """Download one source file; return its lock entry."""
    url = raw_url(source)
    check_url(url)
    opener = opener or urllib.request.build_opener(_NoRedirect)
    req = urllib.request.Request(url, headers={"User-Agent": "adblock-dataset-fetch/0.1"})
    target = out_dir / source["name"] / source["commit"] / Path(source["path"]).name
    target.parent.mkdir(parents=True, exist_ok=True)
    h = hashlib.sha256()
    size = 0
    tmp = target.with_suffix(target.suffix + ".part")
    with opener.open(req, timeout=60) as resp, open(tmp, "wb") as fh:
        status = getattr(resp, "status", 200)
        if status != 200:
            raise FetchError(f"{source['name']}: HTTP {status}")
        while True:
            chunk = resp.read(1 << 20)
            if not chunk:
                break
            size += len(chunk)
            if size > max_bytes:
                tmp.unlink(missing_ok=True)
                raise FetchError(f"{source['name']}: file larger than {max_bytes} bytes")
            h.update(chunk)
            fh.write(chunk)
    tmp.replace(target)
    return {
        "name": source["name"],
        "url": url,
        "commit": source["commit"],
        "sha256": h.hexdigest(),
        "bytes": size,
        "downloaded_at": _dt.date.today().isoformat(),
        "local_path": str(target),
    }
