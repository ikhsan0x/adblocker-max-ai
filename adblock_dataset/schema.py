"""Record schema, label tiers and validation for the JSON Lines dataset.

One record describes one ad creative or one candidate. Metadata lives in
JSONL; image assets live in separate files referenced by ``asset_path``.
"""

from __future__ import annotations

import datetime as _dt
import json
import re
from pathlib import Path, PurePosixPath
from typing import Any, Iterable, Iterator

from .hostnames import hostname_only, is_valid_hostname
from .sanitize import find_personal_data

# Label tiers from the dataset guide.
LABELS = ("non_ad", "non_gambling_ad", "gambling_ad", "uncertain")
# Labels that may be used for the main supervised training set.
TRAINABLE_LABELS = ("non_ad", "non_gambling_ad", "gambling_ad")

LABEL_STATUSES = ("verified", "unverified", "disputed")

# What a label is based on. Filter/blocklist membership is only ever a
# candidate signal and can never support a positive label on its own.
LABEL_EVIDENCE = (
    "filter_candidate",     # entry in a filter list or DNS blocklist
    "human_review",         # one annotator looked at the material
    "double_review",        # two annotators agreed (or a disagreement was resolved)
    "ocr",                  # text came from OCR, no human check yet
    "synthetic_fixture",    # made-up fixture with a known label (tests only)
    "licensed_dataset",     # label shipped by a licensed third-party dataset
)
CANDIDATE_ONLY_EVIDENCE = ("filter_candidate", "ocr")

# Kinds of content, so the model can tell promotion from discussion.
CONTENT_TYPES = (
    "gambling_ad",          # a promotion for betting, casino, lottery (togel) or similar
    "affiliate_link",       # a link or banner that sends traffic to an operator
    "operator_page",        # the gambling operator's own page
    "news",                 # journalism about gambling
    "education",            # awareness or research material
    "support",              # help for people affected by gambling
    "discussion",           # general talk, forum posts, opinion
    "other_ad",             # an ad for something unrelated to gambling
    "other",                # anything else
    "unknown",
)
# Content that must never be blocked; used by the false-positive evaluation.
PROTECTED_CONTENT_TYPES = ("news", "education", "support", "discussion")

SOURCE_KINDS = ("filter_list", "dns_blocklist", "licensed_dataset", "synthetic_fixture", "manual_capture")

REQUIRED_FIELDS = (
    "sample_id",
    "source_name",
    "source_url",
    "source_version",
    "collected_at",
    "asset_path",
    "page_text",
    "hostname",
    "ad_candidate",
    "gambling_ad",
    "label_status",
    "label_evidence",
    "bbox",
    "split_group",
    "license",
    "notes",
)
# Extra fields added on top of the guide's example record.
OPTIONAL_FIELDS = (
    "label",            # one of LABELS, or null while the record is only a candidate
    "language",         # BCP-47 tag such as "id" or "en"
    "content_type",     # one of CONTENT_TYPES
    "source_kind",      # one of SOURCE_KINDS
    "source_sha256",    # checksum of the downloaded source file
    "label_reason",     # why the label was given
    "annotations",      # list of {"annotator": str, "label": str}
    "transforms",       # list of preprocessing steps applied to the record
    "image_size",       # [width, height] of the asset in pixels
)
ALL_FIELDS = REQUIRED_FIELDS + OPTIONAL_FIELDS

SAMPLE_ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{2,80}$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


class ValidationError(ValueError):
    pass


def expected_flags(label: str) -> tuple[bool | None, bool | None]:
    """Return the ``(ad_candidate, gambling_ad)`` values a label implies."""
    return {
        "non_ad": (False, False),
        "non_gambling_ad": (True, False),
        "gambling_ad": (True, True),
        "uncertain": (None, None),
    }[label]


def validate_record(rec: dict[str, Any], *, base_dir: Path | None = None) -> list[str]:
    """Return a list of human-readable problems; an empty list means valid.

    ``base_dir`` is the dataset directory; when given, ``asset_path`` must
    point to an existing file inside it.
    """
    errors: list[str] = []
    if not isinstance(rec, dict):
        return ["record is not a JSON object"]

    for field in REQUIRED_FIELDS:
        if field not in rec:
            errors.append(f"missing field: {field}")
    unknown = sorted(set(rec) - set(ALL_FIELDS))
    if unknown:
        errors.append(f"unknown fields: {', '.join(unknown)}")
    if errors:
        return errors

    sid = rec["sample_id"]
    if not isinstance(sid, str) or not SAMPLE_ID_RE.match(sid):
        errors.append("sample_id must be lower-case letters, digits, '.', '_' or '-'")
    elif "@" in sid:
        errors.append("sample_id must not contain personal data")

    for field in ("source_name", "source_version", "split_group", "license"):
        if not isinstance(rec[field], str) or not rec[field].strip():
            errors.append(f"{field} must be a non-empty string")

    url = rec["source_url"]
    if not isinstance(url, str) or not url.startswith("https://"):
        errors.append("source_url must be an https URL")
    elif "?" in url or "#" in url or "@" in url.split("/")[2]:
        errors.append("source_url must not carry a query, fragment or credentials")

    try:
        _dt.date.fromisoformat(str(rec["collected_at"]))
    except ValueError:
        errors.append("collected_at must be an ISO date (YYYY-MM-DD)")

    asset = rec["asset_path"]
    if asset is not None:
        if not isinstance(asset, str) or "://" in asset:
            errors.append("asset_path must be a local relative path, not a URL")
        else:
            p = PurePosixPath(asset)
            if p.is_absolute() or ".." in p.parts:
                errors.append("asset_path must stay inside the dataset directory")
            elif base_dir is not None and not (base_dir / asset).is_file():
                errors.append(f"asset_path does not exist: {asset}")

    text = rec["page_text"]
    if not isinstance(text, str):
        errors.append("page_text must be a string")
    else:
        leaks = find_personal_data(text)
        if leaks:
            errors.append(f"page_text still contains: {', '.join(leaks)}")

    host = rec["hostname"]
    if host is not None:
        if not isinstance(host, str) or not is_valid_hostname(host) or hostname_only(host) != host:
            errors.append("hostname must be a bare lower-case hostname (no scheme, path, port or query)")

    for field in ("ad_candidate", "gambling_ad"):
        if rec[field] not in (True, False, None):
            errors.append(f"{field} must be true, false or null")

    status = rec["label_status"]
    if status not in LABEL_STATUSES:
        errors.append(f"label_status must be one of {LABEL_STATUSES}")
    evidence = rec["label_evidence"]
    if evidence not in LABEL_EVIDENCE:
        errors.append(f"label_evidence must be one of {LABEL_EVIDENCE}")

    errors.extend(_validate_bbox(rec["bbox"], rec.get("image_size")))

    if not isinstance(rec["notes"], str):
        errors.append("notes must be a string")

    errors.extend(_validate_label_rules(rec))
    errors.extend(_validate_optional(rec))
    return errors


def _validate_bbox(bbox: Any, image_size: Any) -> list[str]:
    if bbox is None:
        return []
    if (
        not isinstance(bbox, list)
        or len(bbox) != 4
        or not all(isinstance(v, int) and not isinstance(v, bool) for v in bbox)
    ):
        return ["bbox must be null or [x_min, y_min, x_max, y_max] in integer pixels"]
    x0, y0, x1, y1 = bbox
    if x0 < 0 or y0 < 0 or x0 >= x1 or y0 >= y1:
        return ["bbox must have 0 <= x_min < x_max and 0 <= y_min < y_max"]
    if isinstance(image_size, list) and len(image_size) == 2:
        w, h = image_size
        if x1 > w or y1 > h:
            return ["bbox lies outside the image"]
    return []


def _validate_label_rules(rec: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    label = rec.get("label")
    evidence = rec["label_evidence"]
    status = rec["label_status"]

    # A blocklist entry or raw OCR is never proof of a gambling ad.
    if evidence in CANDIDATE_ONLY_EVIDENCE and rec["gambling_ad"] is True:
        errors.append(f"gambling_ad cannot be true when label_evidence is {evidence}")
    if evidence in CANDIDATE_ONLY_EVIDENCE and status == "verified":
        errors.append(f"label_status cannot be verified when label_evidence is {evidence}")

    if label is None:
        if status == "verified":
            errors.append("a verified record needs a label")
        if rec["gambling_ad"] is not None:
            errors.append("gambling_ad must be null until the record has a label")
        return errors

    if label not in LABELS:
        return errors + [f"label must be one of {LABELS} or null"]

    ad, gambling = expected_flags(label)
    if label != "uncertain":
        if rec["ad_candidate"] is not ad:
            errors.append(f"label {label} needs ad_candidate={str(ad).lower()}")
        if rec["gambling_ad"] is not gambling:
            errors.append(f"label {label} needs gambling_ad={str(gambling).lower()}")
        if status != "verified":
            errors.append(f"label {label} needs label_status=verified (use 'uncertain' otherwise)")
        if evidence in CANDIDATE_ONLY_EVIDENCE:
            errors.append(f"label {label} cannot rest on {evidence} alone")
    elif rec["gambling_ad"] is not None:
        errors.append("label uncertain needs gambling_ad=null")

    if not rec.get("label_reason") and evidence != "synthetic_fixture":
        errors.append("a labelled record needs label_reason")
    return errors


def _validate_optional(rec: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    ct = rec.get("content_type")
    if ct is not None and ct not in CONTENT_TYPES:
        errors.append(f"content_type must be one of {CONTENT_TYPES}")
    if rec.get("label") == "gambling_ad" and ct in PROTECTED_CONTENT_TYPES:
        errors.append(f"content_type {ct} cannot be labelled gambling_ad")
    kind = rec.get("source_kind")
    if kind is not None and kind not in SOURCE_KINDS:
        errors.append(f"source_kind must be one of {SOURCE_KINDS}")
    sha = rec.get("source_sha256")
    if sha is not None and not (isinstance(sha, str) and SHA256_RE.match(sha)):
        errors.append("source_sha256 must be 64 lower-case hex characters")
    lang = rec.get("language")
    if lang is not None and not (isinstance(lang, str) and re.match(r"^[a-z]{2,3}(-[A-Za-z0-9]{2,8})*$", lang)):
        errors.append("language must be a BCP-47 tag such as 'id' or 'en'")
    anns = rec.get("annotations")
    if anns is not None:
        if not isinstance(anns, list) or not all(
            isinstance(a, dict) and isinstance(a.get("annotator"), str) and a.get("label") in LABELS for a in anns
        ):
            errors.append("annotations must be a list of {annotator, label}")
        elif rec["label_evidence"] == "double_review" and len({a["annotator"] for a in anns}) < 2:
            errors.append("double_review needs annotations from two different annotators")
    size = rec.get("image_size")
    if size is not None and not (
        isinstance(size, list) and len(size) == 2 and all(isinstance(v, int) and v > 0 for v in size)
    ):
        errors.append("image_size must be [width, height] in positive integers")
    transforms = rec.get("transforms")
    if transforms is not None and not (isinstance(transforms, list) and all(isinstance(t, str) for t in transforms)):
        errors.append("transforms must be a list of strings")
    return errors


def read_jsonl(path: Path) -> Iterator[tuple[int, dict[str, Any] | None, str | None]]:
    """Yield ``(line_number, record, parse_error)`` for each non-empty line."""
    with open(path, encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                continue
            try:
                yield n, json.loads(line), None
            except json.JSONDecodeError as exc:
                yield n, None, f"invalid JSON: {exc.msg}"


def write_jsonl(path: Path, records: Iterable[dict[str, Any]]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with open(path, "w", encoding="utf-8") as fh:
        for rec in records:
            fh.write(json.dumps(rec, ensure_ascii=False, sort_keys=False) + "\n")
            count += 1
    return count


def validate_file(path: Path, *, base_dir: Path | None = None) -> dict[str, list[str]]:
    """Validate every record; return ``{"line N (sample_id)": [problems]}``."""
    problems: dict[str, list[str]] = {}
    seen: set[str] = set()
    for n, rec, err in read_jsonl(path):
        key = f"line {n}"
        if err:
            problems[key] = [err]
            continue
        errs = validate_record(rec, base_dir=base_dir)
        sid = rec.get("sample_id") if isinstance(rec, dict) else None
        if sid in seen:
            errs.append("duplicate sample_id")
        if sid:
            seen.add(sid)
            key = f"{key} ({sid})"
        if errs:
            problems[key] = errs
    return problems
