import shutil
import tempfile
import unittest
from pathlib import Path

from adblock_dataset.audit import audit_records, report_markdown
from adblock_dataset.split import assign_splits
from tests.helpers import FIXTURES, fixture_records, one


class AuditTests(unittest.TestCase):
    def test_fixtures_pass(self):
        records = fixture_records()
        report = audit_records(records, base_dir=FIXTURES, splits=assign_splits(records))
        self.assertTrue(report["ok"], report_markdown(report))
        self.assertEqual(report["missing_classes"], [])
        self.assertEqual(report["duplicate_images"], [])

    def test_detects_problems(self):
        records = fixture_records()
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            shutil.copytree(FIXTURES / "assets", base / "assets")
            broken = one(records, "gambling_ad")
            (base / broken["asset_path"]).write_bytes(b"\x89PNG\r\n\x1a\ntruncated")
            records = [r for r in records if r["sample_id"] != broken["sample_id"]] + [broken]

            conflict = one(records, "non_gambling_ad")
            conflict["sample_id"] = "conflict-1"
            conflict["page_text"] = next(r for r in records if r["label"] == "gambling_ad")["page_text"]
            leak = one(records, "non_ad")
            leak["sample_id"] = "leak-1"
            leak["page_text"] = "kontak saya: orang@mail.example"
            fake_pos = one(records, "uncertain")
            fake_pos.update(sample_id="fake-1", label_evidence="filter_candidate", gambling_ad=True)

            report = audit_records(records + [conflict, leak, fake_pos], base_dir=base)
        self.assertFalse(report["ok"])
        self.assertIn(broken["sample_id"], report["broken_images"])
        self.assertTrue(any("conflict-1" in group for group in report["label_conflicts"]))
        self.assertIn("leak-1", report["personal_data"])
        self.assertIn("fake-1", report["blocklist_only_positive"])
        self.assertIn("fake-1", report["schema_problems"])


if __name__ == "__main__":
    unittest.main()
