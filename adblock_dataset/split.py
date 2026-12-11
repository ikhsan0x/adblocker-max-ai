"""Group-based train/validation/test split.

Records are split by ``split_group`` (domain, campaign or source), never by
shuffling single images, so near-identical creatives from one campaign cannot
leak between splits. Records whose text is identical after normalisation are
merged into one group even when their ``split_group`` differs.

``uncertain`` and unlabelled records are kept out of the supervised splits.
"""

from __future__ import annotations

import hashlib
import re
from collections import Counter, defaultdict
from typing import Any, Iterable

from .schema import TRAINABLE_LABELS

DEFAULT_RATIOS = {"train": 0.8, "validation": 0.1, "test": 0.1}


def text_fingerprint(text: str) -> str | None:
    norm = re.sub(r"[^0-9a-z]+", " ", (text or "").lower()).strip()
    if len(norm) < 12:
        return None
    return hashlib.sha256(norm.encode()).hexdigest()[:20]


class _UnionFind:
    def __init__(self) -> None:
        self.parent: dict[str, str] = {}

    def find(self, x: str) -> str:
        self.parent.setdefault(x, x)
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: str, b: str) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            # Keep the lexicographically smaller root for determinism.
            if rb < ra:
                ra, rb = rb, ra
            self.parent[rb] = ra


def merged_groups(records: list[dict[str, Any]]) -> dict[str, str]:
    """Map ``sample_id`` -> merged group key (split_group joined by shared text)."""
    uf = _UnionFind()
    by_fp: dict[str, str] = {}
    for rec in records:
        g = "g:" + rec["split_group"]
        uf.find(g)
        fp = text_fingerprint(rec.get("page_text", ""))
        if fp:
            if fp in by_fp:
                uf.union(g, by_fp[fp])
            else:
                by_fp[fp] = g
    return {rec["sample_id"]: uf.find("g:" + rec["split_group"]) for rec in records}


def _stable_hash(value: str, seed: str) -> str:
    return hashlib.sha256(f"{seed}|{value}".encode()).hexdigest()


def assign_splits(
    records: Iterable[dict[str, Any]],
    *,
    ratios: dict[str, float] | None = None,
    seed: str = "adblock-dataset-v1",
) -> dict[str, list[dict[str, Any]]]:
    """Return ``{"train": [...], "validation": [...], "test": [...], "excluded": [...]}``.

    Groups are assigned whole. Within each dominant label the groups are
    visited in a seeded hash order and given to the split that is furthest
    below its target share, which keeps classes present in every split when
    there are enough groups.
    """
    ratios = ratios or DEFAULT_RATIOS
    total_ratio = sum(ratios.values())
    ratios = {k: v / total_ratio for k, v in ratios.items()}

    records = list(records)
    trainable = [r for r in records if r.get("label") in TRAINABLE_LABELS]
    excluded = [r for r in records if r.get("label") not in TRAINABLE_LABELS]

    group_of = merged_groups(trainable)
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for rec in trainable:
        groups[group_of[rec["sample_id"]]].append(rec)

    def dominant(members: list[dict[str, Any]]) -> str:
        return Counter(m["label"] for m in members).most_common(1)[0][0]

    by_label: dict[str, list[str]] = defaultdict(list)
    for key, members in groups.items():
        by_label[dominant(members)].append(key)

    out: dict[str, list[dict[str, Any]]] = {name: [] for name in ratios}
    for label in sorted(by_label):
        keys = sorted(by_label[label], key=lambda k: _stable_hash(k, seed))
        label_total = sum(len(groups[k]) for k in keys)
        filled = {name: 0 for name in ratios}
        # When a label has enough groups, seed every non-train split with one
        # group first so validation and test always see each class.
        seeded = 0
        if len(keys) >= len(ratios):
            for name in [n for n in reversed(list(ratios)) if ratios[n] > 0 and n != "train"]:
                key = keys[seeded]
                filled[name] += len(groups[key])
                out[name].extend(groups[key])
                seeded += 1
        for key in keys[seeded:]:
            size = len(groups[key])
            # Pick the split with the largest remaining deficit; ties go to
            # the split listed first (train) so tiny datasets train on something.
            target = {name: ratios[name] * label_total for name in ratios}
            best = max(ratios, key=lambda n: (target[n] - filled[n], -list(ratios).index(n)))
            filled[best] += size
            out[best].extend(groups[key])
    for name in out:
        out[name].sort(key=lambda r: r["sample_id"])
    out["excluded"] = sorted(excluded, key=lambda r: r["sample_id"])
    return out


def leakage(splits: dict[str, list[dict[str, Any]]]) -> list[str]:
    """Return problems where one group or one text appears in two splits."""
    problems = []
    seen_group: dict[str, str] = {}
    seen_text: dict[str, str] = {}
    for name in ("train", "validation", "test"):
        for rec in splits.get(name, []):
            g = rec["split_group"]
            if g in seen_group and seen_group[g] != name:
                problems.append(f"group {g} in both {seen_group[g]} and {name}")
            seen_group.setdefault(g, name)
            fp = text_fingerprint(rec.get("page_text", ""))
            if fp:
                if fp in seen_text and seen_text[fp] != name:
                    problems.append(f"same text ({rec['sample_id']}) in both {seen_text[fp]} and {name}")
                seen_text.setdefault(fp, name)
    return problems
