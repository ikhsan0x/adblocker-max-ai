import tempfile
import unittest
from pathlib import Path

from adblock_dataset.fixtures import build_fixture_records, write_fixtures
from adblock_dataset.images import image_info
from tests.helpers import FIXTURES


class FixtureTests(unittest.TestCase):
    def test_committed_fixtures_match_generator(self):
        with tempfile.TemporaryDirectory() as d:
            write_fixtures(Path(d))
            self.assertEqual((Path(d) / "records.jsonl").read_text(), (FIXTURES / "records.jsonl").read_text())
            for png in (Path(d) / "assets").iterdir():
                self.assertEqual(png.read_bytes(), (FIXTURES / "assets" / png.name).read_bytes(), png.name)

    def test_only_reserved_hosts(self):
        records, assets = build_fixture_records()
        for rec in records:
            self.assertTrue(rec["hostname"].endswith(".invalid"), rec["hostname"])
        for data in assets.values():
            self.assertIsNotNone(image_info_bytes(data))


def image_info_bytes(data):
    with tempfile.NamedTemporaryFile(suffix=".png") as fh:
        fh.write(data)
        fh.flush()
        return image_info(Path(fh.name))


if __name__ == "__main__":
    unittest.main()
