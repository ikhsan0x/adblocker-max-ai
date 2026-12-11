"""Evaluate predictions: precision/recall per language and source, plus the
false-positive rate on content that must never be blocked (news, education,
support and general discussion about gambling)."""

from __future__ import annotations

from collections import defaultdict
from typing import Any, Callable, Iterable

from .schema import PROTECTED_CONTENT_TYPES, TRAINABLE_LABELS


def _metrics(tp: int, fp: int, fn: int, tn: int) -> dict[str, Any]:
    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / (tp + fn) if tp + fn else None
    f1 = (2 * precision * recall / (precision + recall)) if precision and recall else None
    fpr = fp / (fp + tn) if fp + tn else None
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "precision": precision,
            "recall": recall, "f1": f1, "false_positive_rate": fpr, "n": tp + fp + fn + tn}


def evaluate(records: Iterable[dict[str, Any]], predictions: dict[str, bool]) -> dict[str, Any]:
    """``predictions`` maps ``sample_id`` -> predicted ``gambling_ad``.

    Only verified records with a trainable label are scored; ``uncertain``
    and unlabelled records are skipped.
    """
    cells: dict[str, dict[str, list[int]]] = defaultdict(lambda: defaultdict(lambda: [0, 0, 0, 0]))
    protected_blocked: list[str] = []
    missing: list[str] = []
    for rec in records:
        if rec.get("label") not in TRAINABLE_LABELS:
            continue
        sid = rec["sample_id"]
        if sid not in predictions:
            missing.append(sid)
            continue
        gold = rec["label"] == "gambling_ad"
        pred = bool(predictions[sid])
        idx = 0 if gold and pred else 1 if pred else 2 if gold else 3
        keys = {
            "overall": "all",
            "language": rec.get("language") or "unknown",
            "source": rec.get("source_name"),
            "content_type": rec.get("content_type") or "unknown",
        }
        for dim, key in keys.items():
            cells[dim][key][idx] += 1
        if pred and rec.get("content_type") in PROTECTED_CONTENT_TYPES:
            protected_blocked.append(sid)

    out: dict[str, Any] = {}
    for dim, groups in cells.items():
        out[dim] = {k: _metrics(*v) for k, v in sorted(groups.items())}
    out["overall"] = out.get("overall", {}).get("all", _metrics(0, 0, 0, 0))
    protected = sum(
        sum(v) for k, v in cells.get("content_type", {}).items() if k in PROTECTED_CONTENT_TYPES
    )
    out["protected_content"] = {
        "n": protected,
        "blocked": sorted(protected_blocked),
        "false_positive_rate": (len(protected_blocked) / protected) if protected else None,
    }
    out["missing_predictions"] = missing
    return out


def predict_all(records: Iterable[dict[str, Any]], fn: Callable[[str], tuple[bool, float]]) -> dict[str, bool]:
    return {r["sample_id"]: fn(r.get("page_text", ""))[0] for r in records}


def format_report(result: dict[str, Any]) -> str:
    def pct(v):
        return "-" if v is None else f"{v:.2f}"

    o = result["overall"]
    lines = [
        f"overall: precision {pct(o['precision'])}, recall {pct(o['recall'])}, f1 {pct(o['f1'])}, n={o['n']}",
        f"protected content (news/education/support/discussion): blocked {len(result['protected_content']['blocked'])}"
        f" of {result['protected_content']['n']} (FPR {pct(result['protected_content']['false_positive_rate'])})",
    ]
    for dim in ("language", "source", "content_type"):
        for key, m in result.get(dim, {}).items():
            lines.append(f"  {dim}={key}: P {pct(m['precision'])} R {pct(m['recall'])} FPR {pct(m['false_positive_rate'])} n={m['n']}")
    return "\n".join(lines)
