import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from adblock_dataset import baseline
from adblock_dataset.cli import main
from adblock_dataset.evaluate import evaluate, predict_all
from tests.helpers import FIXTURES, fixture_records


class EvaluateTests(unittest.TestCase):
    def setUp(self):
        self.records = fixture_records()

    def test_metrics_arithmetic(self):
        recs = [
            {"sample_id": "p1", "label": "gambling_ad", "content_type": "gambling_ad", "language": "id"},
            {"sample_id": "p2", "label": "gambling_ad", "content_type": "gambling_ad", "language": "id"},
            {"sample_id": "n1", "label": "non_ad", "content_type": "news", "language": "id"},
            {"sample_id": "n2", "label": "non_gambling_ad", "content_type": "other_ad", "language": "en"},
            {"sample_id": "u1", "label": "uncertain"},
        ]
        result = evaluate(recs, {"p1": True, "p2": False, "n1": True, "n2": False, "u1": True})
        o = result["overall"]
        self.assertEqual((o["tp"], o["fp"], o["fn"], o["tn"]), (1, 1, 1, 1))
        self.assertEqual(o["precision"], 0.5)
        self.assertEqual(o["recall"], 0.5)
        self.assertEqual(result["protected_content"]["blocked"], ["n1"])
        self.assertEqual(result["protected_content"]["false_positive_rate"], 1.0)
        self.assertIn("id", result["language"])

    def test_naive_keywords_block_news_and_support(self):
        preds = predict_all(self.records, lambda t: baseline.score(t, "naive"))
        result = evaluate(self.records, preds)
        self.assertGreater(result["protected_content"]["false_positive_rate"], 0.5)

    def test_promo_baseline_leaves_protected_content_alone(self):
        preds = predict_all(self.records, lambda t: baseline.score(t, "promo"))
        result = evaluate(self.records, preds)
        self.assertEqual(result["protected_content"]["blocked"], [])
        self.assertGreater(result["overall"]["recall"], 0.8)

    def test_place_names_with_bandar_are_not_gambling(self):
        self.assertFalse(baseline.score("Tiket ke Bandar Lampung, pesan sekarang dapat bonus bagasi.", "promo")[0])
        self.assertFalse(baseline.score("Promo parkir bandar udara, daftar member.", "promo")[0])
        self.assertTrue(baseline.score("Bandar togel terpercaya, daftar sekarang.", "promo")[0])

    def test_warning_news_is_context(self):
        text = "Warga diminta waspada pesan berisi link alternatif situs togel."
        self.assertFalse(baseline.score(text, "promo")[0])

    def test_bet_substring_is_not_a_match(self):
        self.assertFalse(baseline.score("Choose between two plans, daftar sekarang", "naive")[0])

    def test_cli_gate_on_protected_fpr(self):
        file = str(FIXTURES / "records.jsonl")
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main(["evaluate", file, "--baseline", "promo", "--max-protected-fpr", "0"]), 0)
            self.assertEqual(main(["evaluate", file, "--baseline", "naive", "--max-protected-fpr", "0"]), 1)

    def test_cli_predictions_file(self):
        with tempfile.TemporaryDirectory() as d:
            pred = Path(d) / "pred.jsonl"
            pred.write_text("".join(
                f'{{"sample_id": "{r["sample_id"]}", "gambling_ad": {"true" if r["label"] == "gambling_ad" else "false"}}}\n'
                for r in self.records
            ))
            with contextlib.redirect_stdout(io.StringIO()):
                code = main(["evaluate", str(FIXTURES / "records.jsonl"), "--predictions", str(pred),
                             "--max-protected-fpr", "0"])
            self.assertEqual(code, 0)


if __name__ == "__main__":
    unittest.main()
