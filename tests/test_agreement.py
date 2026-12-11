import unittest

from adblock_dataset.agreement import agreement_report, apply_annotations, cohen_kappa
from adblock_dataset.schema import validate_record
from tests.helpers import fixture_records, one


class AgreementTests(unittest.TestCase):
    def test_kappa(self):
        self.assertEqual(cohen_kappa([("a", "a"), ("b", "b")]), 1.0)
        self.assertAlmostEqual(cohen_kappa([("a", "a"), ("a", "b"), ("b", "a"), ("b", "b")]), 0.0)
        self.assertIsNone(cohen_kappa([]))

    def _candidate(self):
        rec = one(fixture_records(), "gambling_ad")
        rec.update(label=None, gambling_ad=None, label_status="unverified", label_evidence="human_review")
        return rec

    def test_agreement_gives_double_review(self):
        rec = apply_annotations(self._candidate(), [
            {"annotator": "a1", "label": "gambling_ad"},
            {"annotator": "a2", "label": "gambling_ad"},
        ], reason="banner promotes slot deposit bonus")
        self.assertEqual(rec["label"], "gambling_ad")
        self.assertEqual(rec["label_evidence"], "double_review")
        self.assertEqual(rec["label_status"], "verified")
        self.assertEqual(validate_record(rec), [])

    def test_disagreement_is_disputed_and_kept_out(self):
        rec = apply_annotations(self._candidate(), [
            {"annotator": "a1", "label": "gambling_ad"},
            {"annotator": "a2", "label": "non_gambling_ad"},
        ], reason="annotators disagree")
        self.assertEqual(rec["label"], "uncertain")
        self.assertEqual(rec["label_status"], "disputed")
        self.assertIsNone(rec["gambling_ad"])
        self.assertEqual(validate_record(rec), [])
        report = agreement_report([rec])
        self.assertEqual(report["disputed"], [rec["sample_id"]])

    def test_rejects_unknown_label(self):
        with self.assertRaises(ValueError):
            apply_annotations(self._candidate(), [{"annotator": "a1", "label": "spam"}], reason="x")


if __name__ == "__main__":
    unittest.main()
