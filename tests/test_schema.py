import unittest

from adblock_dataset.schema import validate_file, validate_record
from tests.helpers import FIXTURES, fixture_records, one


class SchemaTests(unittest.TestCase):
    def setUp(self):
        self.records = fixture_records()

    def assertInvalid(self, rec, needle):
        errors = validate_record(rec)
        self.assertTrue(any(needle in e for e in errors), errors)

    def test_committed_fixtures_are_valid(self):
        self.assertEqual(validate_file(FIXTURES / "records.jsonl", base_dir=FIXTURES), {})

    def test_generated_fixtures_are_valid(self):
        for rec in self.records:
            self.assertEqual(validate_record(rec), [], rec["sample_id"])

    def test_missing_and_unknown_fields(self):
        rec = one(self.records, "non_ad")
        del rec["license"]
        self.assertInvalid(rec, "missing field: license")
        rec = one(self.records, "non_ad")
        rec["cookie"] = "x"
        self.assertInvalid(rec, "unknown fields: cookie")

    def test_blocklist_entry_is_never_a_positive_label(self):
        rec = one(self.records, "gambling_ad")
        rec["label_evidence"] = "filter_candidate"
        self.assertInvalid(rec, "gambling_ad cannot be true when label_evidence is filter_candidate")
        self.assertInvalid(rec, "cannot rest on filter_candidate alone")

    def test_unlabelled_candidate_must_keep_gambling_null(self):
        rec = one(self.records, "gambling_ad")
        rec.update(label=None, label_status="unverified", label_evidence="human_review")
        self.assertInvalid(rec, "gambling_ad must be null until the record has a label")

    def test_label_needs_matching_flags_and_verification(self):
        rec = one(self.records, "non_gambling_ad")
        rec["gambling_ad"] = True
        self.assertInvalid(rec, "needs gambling_ad=false")
        rec = one(self.records, "gambling_ad")
        rec["label_status"] = "unverified"
        self.assertInvalid(rec, "needs label_status=verified")
        rec = one(self.records, "uncertain")
        rec["gambling_ad"] = True
        self.assertInvalid(rec, "label uncertain needs gambling_ad=null")

    def test_news_cannot_be_labelled_gambling_ad(self):
        rec = one(self.records, "gambling_ad")
        rec["content_type"] = "news"
        self.assertInvalid(rec, "content_type news cannot be labelled gambling_ad")

    def test_hostname_must_be_bare(self):
        rec = one(self.records, "non_ad")
        for bad in ["https://example.invalid", "example.invalid/path", "example.invalid:80", "Example.invalid"]:
            rec["hostname"] = bad
            self.assertInvalid(rec, "hostname must be a bare")

    def test_asset_path_must_be_local(self):
        rec = one(self.records, "gambling_ad")
        rec["asset_path"] = "https://cdn.example.invalid/banner.png"
        self.assertInvalid(rec, "not a URL")
        rec["asset_path"] = "../outside.png"
        self.assertInvalid(rec, "inside the dataset directory")
        rec["asset_path"] = "assets/missing.png"
        errors = validate_record(rec, base_dir=FIXTURES)
        self.assertTrue(any("does not exist" in e for e in errors))

    def test_page_text_without_personal_data(self):
        rec = one(self.records, "non_ad")
        rec["page_text"] = "hubungi saya di orang@mail.example"
        self.assertInvalid(rec, "page_text still contains: email")
        rec["page_text"] = "klik https://x.example.invalid/?ref=1"
        self.assertInvalid(rec, "page_text still contains: url")

    def test_source_url_has_no_query(self):
        rec = one(self.records, "non_ad")
        rec["source_url"] = "https://github.com/x/y?token=1"
        self.assertInvalid(rec, "source_url must not carry")
        rec["source_url"] = "http://github.com/x/y"
        self.assertInvalid(rec, "https URL")

    def test_bbox_rules(self):
        rec = one(self.records, "gambling_ad")
        rec["bbox"] = [10, 10, 5, 20]
        self.assertInvalid(rec, "x_min < x_max")
        rec["bbox"] = [0, 0, 999, 10]
        self.assertInvalid(rec, "outside the image")
        rec["bbox"] = [0, 0, 1.5, 10]
        self.assertInvalid(rec, "integer pixels")

    def test_double_review_needs_two_annotators(self):
        rec = one(self.records, "gambling_ad")
        rec["label_evidence"] = "double_review"
        rec["annotations"] = [{"annotator": "a1", "label": "gambling_ad"}, {"annotator": "a1", "label": "gambling_ad"}]
        self.assertInvalid(rec, "two different annotators")

    def test_human_label_needs_reason(self):
        rec = one(self.records, "gambling_ad")
        rec["label_evidence"] = "human_review"
        rec.pop("label_reason")
        self.assertInvalid(rec, "needs label_reason")


if __name__ == "__main__":
    unittest.main()
