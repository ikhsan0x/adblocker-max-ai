import unittest

from adblock_dataset.split import assign_splits, leakage, merged_groups
from tests.helpers import fixture_records


class SplitTests(unittest.TestCase):
    def setUp(self):
        self.records = fixture_records()

    def test_groups_never_cross_splits(self):
        splits = assign_splits(self.records)
        self.assertEqual(leakage(splits), [])
        where = {}
        for name in ("train", "validation", "test"):
            for rec in splits[name]:
                self.assertEqual(where.setdefault(rec["split_group"], name), name)

    def test_uncertain_and_unlabelled_are_excluded(self):
        extra = dict(self.records[0], sample_id="cand-x", label=None, gambling_ad=None,
                     label_status="unverified", label_evidence="filter_candidate")
        splits = assign_splits(self.records + [extra])
        excluded = {r["sample_id"] for r in splits["excluded"]}
        self.assertIn("cand-x", excluded)
        self.assertTrue(all(r["label"] != "uncertain" for n in ("train", "validation", "test") for r in splits[n]))
        self.assertTrue({r["sample_id"] for r in self.records if r["label"] == "uncertain"} <= excluded)

    def test_every_split_sees_every_class_on_fixtures(self):
        splits = assign_splits(self.records)
        for name in ("train", "validation", "test"):
            labels = {r["label"] for r in splits[name]}
            self.assertEqual(labels, {"gambling_ad", "non_gambling_ad", "non_ad"}, name)

    def test_deterministic(self):
        a = assign_splits(self.records)
        b = assign_splits(list(reversed(self.records)))
        for name in a:
            self.assertEqual([r["sample_id"] for r in a[name]], [r["sample_id"] for r in b[name]])

    def test_same_text_from_two_domains_is_one_group(self):
        r1 = dict(self.records[0], sample_id="dup-1", split_group="domain:a.invalid")
        r2 = dict(self.records[0], sample_id="dup-2", split_group="domain:b.invalid")
        groups = merged_groups([r1, r2])
        self.assertEqual(groups["dup-1"], groups["dup-2"])
        splits = assign_splits(self.records + [r1, r2])
        self.assertEqual(leakage(splits), [])
        homes = {n for n in ("train", "validation", "test") for r in splits[n] if r["sample_id"] in ("dup-1", "dup-2")}
        self.assertEqual(len(homes), 1)


if __name__ == "__main__":
    unittest.main()
