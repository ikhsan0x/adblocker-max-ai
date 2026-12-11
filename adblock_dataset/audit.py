"""Quality audit: schema problems, duplicates, broken images, label conflicts,
class balance, bounding boxes, leftover personal data and split leakage."""

from __future__ import annotations

import hashlib
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from .images import image_info
from .sanitize import find_personal_data
from .schema import LABELS, validate_record
from .split import leakage, text_fingerprint


def audit_records(records: list[dict[str, Any]], *, base_dir: Path | None = None,
                  splits: dict[str, list[dict[str, Any]]] | None = None) -> dict[str, Any]:
    report: dict[str, Any] = {"records": len(records)}

    schema_problems = {}
    for rec in records:
        errs = validate_record(rec, base_dir=base_dir)
        if errs:
            schema_problems[rec.get("sample_id", "?")] = errs
    report["schema_problems"] = schema_problems

    ids = Counter(r.get("sample_id") for r in records)
    report["duplicate_sample_ids"] = sorted(k for k, v in ids.items() if v > 1)

    # Same text with different labels points to a labelling mistake.
    by_text: dict[str, set[str]] = defaultdict(set)
    text_members: dict[str, list[str]] = defaultdict(list)
    for rec in records:
        fp = text_fingerprint(rec.get("page_text", ""))
        if fp:
            text_members[fp].append(rec["sample_id"])
            if rec.get("label") in LABELS and rec.get("label") != "uncertain":
                by_text[fp].add(rec["label"])
    report["duplicate_texts"] = [sorted(v) for v in text_members.values() if len(v) > 1]
    report["label_conflicts"] = [sorted(text_members[fp]) for fp, labels in by_text.items() if len(labels) > 1]

    labels = Counter(r.get("label") or "unlabelled" for r in records)
    report["label_counts"] = dict(sorted(labels.items()))
    trainable = {k: labels.get(k, 0) for k in ("non_ad", "non_gambling_ad", "gambling_ad")}
    present = [v for v in trainable.values() if v]
    report["imbalance_ratio"] = (max(present) / min(present)) if len(present) == len(trainable) else None
    report["missing_classes"] = [k for k, v in trainable.items() if not v]

    report["by_language"] = dict(Counter(r.get("language") or "unknown" for r in records))
    report["by_source"] = dict(Counter(r.get("source_name") for r in records))

    broken, bbox_bad, dup_images = [], [], []
    seen_hash: dict[str, str] = {}
    if base_dir is not None:
        for rec in records:
            asset = rec.get("asset_path")
            if not asset:
                continue
            path = base_dir / asset
            info = image_info(path)
            if info is None:
                broken.append(rec["sample_id"])
                continue
            _, w, h = info
            bbox = rec.get("bbox")
            if bbox and (bbox[2] > w or bbox[3] > h):
                bbox_bad.append(rec["sample_id"])
            size = rec.get("image_size")
            if size and size != [w, h]:
                bbox_bad.append(rec["sample_id"])
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest in seen_hash:
                dup_images.append([seen_hash[digest], rec["sample_id"]])
            else:
                seen_hash[digest] = rec["sample_id"]
    report["broken_images"] = broken
    report["bbox_or_size_mismatch"] = sorted(set(bbox_bad))
    report["duplicate_images"] = dup_images

    report["personal_data"] = sorted(
        r["sample_id"] for r in records if find_personal_data(r.get("page_text", ""))
    )
    report["blocklist_only_positive"] = sorted(
        r["sample_id"] for r in records
        if r.get("label_evidence") == "filter_candidate" and r.get("gambling_ad") is True
    )
    if splits is not None:
        report["split_sizes"] = {k: len(v) for k, v in splits.items()}
        report["split_leakage"] = leakage(splits)
    report["ok"] = not any(
        report[k] for k in (
            "schema_problems", "duplicate_sample_ids", "label_conflicts", "broken_images",
            "bbox_or_size_mismatch", "personal_data", "blocklist_only_positive",
        )
    ) and not report.get("split_leakage")
    return report


def report_markdown(report: dict[str, Any]) -> str:
    lines = ["# Dataset audit", "", f"- records: {report['records']}", f"- ok: {report['ok']}"]
    for key in ("label_counts", "imbalance_ratio", "missing_classes", "by_language", "by_source", "split_sizes"):
        if key in report:
            lines.append(f"- {key}: {report[key]}")
    for key in ("schema_problems", "duplicate_sample_ids", "duplicate_texts", "label_conflicts",
                "broken_images", "bbox_or_size_mismatch", "duplicate_images", "personal_data",
                "blocklist_only_positive", "split_leakage"):
        value = report.get(key)
        if value:
            lines.append(f"- {key}: {len(value)}")
            items = list(value.items()) if isinstance(value, dict) else list(value)
            for item in items[:20]:
                lines.append(f"  - {item}")
    return "\n".join(lines) + "\n"
