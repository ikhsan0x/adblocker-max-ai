"""Two-annotator agreement and resolution.

The guide asks for two annotators on important samples, with disagreements
resolved before a record enters the training data. This module merges
annotations, measures agreement (Cohen's kappa) and marks disagreements as
``disputed`` so they stay out of training until someone resolves them.
"""

from __future__ import annotations

from collections import Counter
from typing import Any, Iterable

from .schema import LABELS, expected_flags


def cohen_kappa(pairs: list[tuple[str, str]]) -> float | None:
    """Cohen's kappa for a list of ``(label_a, label_b)`` pairs."""
    n = len(pairs)
    if n == 0:
        return None
    observed = sum(a == b for a, b in pairs) / n
    ca = Counter(a for a, _ in pairs)
    cb = Counter(b for _, b in pairs)
    expected = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / (n * n)
    if expected == 1:
        return 1.0
    return (observed - expected) / (1 - expected)


def apply_annotations(rec: dict[str, Any], annotations: list[dict[str, str]], *, reason: str) -> dict[str, Any]:
    """Return a copy of ``rec`` labelled from one or more annotations.

    * one annotator -> ``human_review``;
    * two or more who agree -> ``double_review``;
    * any disagreement -> ``uncertain`` with ``label_status`` disputed.
    """
    for a in annotations:
        if a.get("label") not in LABELS:
            raise ValueError(f"unknown label {a.get('label')!r}")
    out = dict(rec)
    out["annotations"] = [{"annotator": a["annotator"], "label": a["label"]} for a in annotations]
    labels = {a["label"] for a in annotations}
    annotators = {a["annotator"] for a in annotations}
    if len(labels) == 1:
        label = labels.pop()
        out["label"] = label
        out["label_evidence"] = "double_review" if len(annotators) >= 2 else "human_review"
        out["label_status"] = "verified" if label != "uncertain" else "unverified"
    else:
        label = "uncertain"
        out["label"] = label
        out["label_evidence"] = "double_review" if len(annotators) >= 2 else "human_review"
        out["label_status"] = "disputed"
    ad, gambling = expected_flags(label)
    if label != "uncertain":
        out["ad_candidate"] = ad
    out["gambling_ad"] = gambling
    out["label_reason"] = reason
    return out


def agreement_report(records: Iterable[dict[str, Any]]) -> dict[str, Any]:
    """Kappa over records that carry annotations from at least two annotators."""
    pairs = []
    disputed = []
    for rec in records:
        anns = rec.get("annotations") or []
        if len({a["annotator"] for a in anns}) >= 2:
            pairs.append((anns[0]["label"], anns[1]["label"]))
            if anns[0]["label"] != anns[1]["label"]:
                disputed.append(rec["sample_id"])
    return {"double_annotated": len(pairs), "kappa": cohen_kappa(pairs), "disputed": disputed}
