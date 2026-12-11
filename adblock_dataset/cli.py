"""Command line entry point: ``python -m adblock_dataset <command>``."""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import sys
from pathlib import Path

from . import baseline, fetch
from .audit import audit_records, report_markdown
from .candidates import import_candidates, sha256_file
from .evaluate import evaluate, format_report, predict_all
from .fixtures import write_fixtures
from .schema import read_jsonl, validate_file, write_jsonl
from .split import assign_splits, leakage


def _load(path: Path) -> list[dict]:
    records = []
    for n, rec, err in read_jsonl(path):
        if err:
            raise SystemExit(f"{path}:{n}: {err}")
        records.append(rec)
    return records


def cmd_fetch(args: argparse.Namespace) -> int:
    sources = fetch.load_sources(args.sources)
    wanted = set(args.only or [])
    lock = []
    for src in sources:
        if wanted and src["name"] not in wanted:
            continue
        entry = fetch.download(src, args.out)
        print(f"{entry['name']}: {entry['bytes']} bytes, sha256 {entry['sha256']}")
        lock.append(entry)
    args.lock.parent.mkdir(parents=True, exist_ok=True)
    existing = {}
    if args.lock.exists():
        existing = {e["name"]: e for e in json.loads(args.lock.read_text())["files"]}
    for e in lock:
        e = dict(e)
        e.pop("local_path", None)
        existing[e["name"]] = e
    args.lock.write_text(json.dumps({"files": sorted(existing.values(), key=lambda e: e["name"])}, indent=2) + "\n")
    return 0


def cmd_import(args: argparse.Namespace) -> int:
    sources = {s["name"]: s for s in fetch.load_sources(args.sources)}
    src = sources.get(args.source)
    if not src:
        raise SystemExit(f"unknown source {args.source}; known: {', '.join(sources)}")
    sha = sha256_file(args.file)
    if args.expect_sha256 and sha != args.expect_sha256:
        raise SystemExit(f"checksum mismatch: {sha} != {args.expect_sha256}")
    collected = args.collected_at or _dt.date.today().isoformat()
    n = write_jsonl(args.out, import_candidates(args.file, source=src, sha256=sha, collected_at=collected,
                                                    limit=args.limit, tld=args.tld))
    print(f"wrote {n} candidate records to {args.out} (sha256 {sha})")
    return 0


def cmd_fixtures(args: argparse.Namespace) -> int:
    n = write_fixtures(args.out)
    print(f"wrote {n} fixture records to {args.out / 'records.jsonl'}")
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    problems = validate_file(args.file, base_dir=args.base_dir)
    for key, errs in problems.items():
        for e in errs:
            print(f"{key}: {e}")
    print("valid" if not problems else f"{len(problems)} invalid records")
    return 0 if not problems else 1


def cmd_split(args: argparse.Namespace) -> int:
    records = _load(args.file)
    ratios = dict(zip(("train", "validation", "test"), args.ratios))
    splits = assign_splits(records, ratios=ratios, seed=args.seed)
    for name, recs in splits.items():
        write_jsonl(args.out / f"{name}.jsonl", recs)
        print(f"{name}: {len(recs)}")
    leaks = leakage(splits)
    for leak in leaks:
        print(f"leak: {leak}")
    return 0 if not leaks else 1


def cmd_audit(args: argparse.Namespace) -> int:
    records = _load(args.file)
    splits = assign_splits(records) if args.with_split else None
    report = audit_records(records, base_dir=args.base_dir, splits=splits)
    text = report_markdown(report)
    if args.out:
        args.out.write_text(text)
    print(text)
    return 0 if report["ok"] else 1


def cmd_evaluate(args: argparse.Namespace) -> int:
    records = _load(args.file)
    if args.predictions:
        preds = {}
        for _, rec, err in read_jsonl(args.predictions):
            if err:
                raise SystemExit(err)
            preds[rec["sample_id"]] = bool(rec["gambling_ad"])
    else:
        preds = predict_all(records, lambda t: baseline.score(t, args.baseline))
    result = evaluate(records, preds)
    print(format_report(result))
    if args.json:
        args.json.write_text(json.dumps(result, indent=2) + "\n")
    limit = args.max_protected_fpr
    fpr = result["protected_content"]["false_positive_rate"]
    if limit is not None and fpr is not None and fpr > limit:
        print(f"FAIL: false-positive rate on protected content {fpr:.2f} > {limit}")
        return 1
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="adblock_dataset", description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)

    s = sub.add_parser("fetch", help="download pinned filter lists (raw.githubusercontent.com only)")
    s.add_argument("--sources", type=Path, default=Path("dataset/sources.json"))
    s.add_argument("--out", type=Path, default=Path("data/raw"))
    s.add_argument("--lock", type=Path, default=Path("dataset/sources.lock.json"))
    s.add_argument("--only", nargs="*")
    s.set_defaults(func=cmd_fetch)

    s = sub.add_parser("import-candidates", help="turn a downloaded list into unlabelled candidate records")
    s.add_argument("--sources", type=Path, default=Path("dataset/sources.json"))
    s.add_argument("--source", required=True)
    s.add_argument("--file", type=Path, required=True)
    s.add_argument("--out", type=Path, required=True)
    s.add_argument("--expect-sha256")
    s.add_argument("--collected-at")
    s.add_argument("--limit", type=int)
    s.add_argument("--tld", help="keep only hostnames under this top-level domain, e.g. id")
    s.set_defaults(func=cmd_import)

    s = sub.add_parser("fixtures", help="write synthetic fixture records and images")
    s.add_argument("--out", type=Path, default=Path("dataset/fixtures"))
    s.set_defaults(func=cmd_fixtures)

    s = sub.add_parser("validate", help="validate a JSONL file against the record schema")
    s.add_argument("file", type=Path)
    s.add_argument("--base-dir", type=Path)
    s.set_defaults(func=cmd_validate)

    s = sub.add_parser("split", help="group-based train/validation/test split")
    s.add_argument("file", type=Path)
    s.add_argument("--out", type=Path, required=True)
    s.add_argument("--ratios", type=float, nargs=3, default=[0.8, 0.1, 0.1])
    s.add_argument("--seed", default="adblock-dataset-v1")
    s.set_defaults(func=cmd_split)

    s = sub.add_parser("audit", help="quality audit")
    s.add_argument("file", type=Path)
    s.add_argument("--base-dir", type=Path)
    s.add_argument("--with-split", action="store_true")
    s.add_argument("--out", type=Path)
    s.set_defaults(func=cmd_audit)

    s = sub.add_parser("evaluate", help="precision/recall and false positives on protected content")
    s.add_argument("file", type=Path)
    s.add_argument("--predictions", type=Path, help="JSONL of {sample_id, gambling_ad}; default runs the keyword baseline")
    s.add_argument("--baseline", choices=["promo", "naive"], default="promo")
    s.add_argument("--max-protected-fpr", type=float)
    s.add_argument("--json", type=Path)
    s.set_defaults(func=cmd_evaluate)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
