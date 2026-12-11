import copy
from pathlib import Path

from adblock_dataset.fixtures import build_fixture_records

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "dataset" / "fixtures"


def fixture_records():
    records, _ = build_fixture_records()
    return copy.deepcopy(records)


def one(records, label):
    return copy.deepcopy(next(r for r in records if r["label"] == label))
