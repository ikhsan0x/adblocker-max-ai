import json
import socket
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from adblock_dataset.candidates import import_candidates, iter_hostnames, parse_list_line, sha256_file
from adblock_dataset.schema import validate_record

SOURCE = {
    "name": "test-list",
    "repo_url": "https://github.com/example/lists",
    "commit": "0" * 40,
    "license": "GPL-3.0",
    "kind": "dns_blocklist",
    "category": "gambling",
    "ad_candidate": None,
}

LIST = """\
# comment
! adblock comment
[Adblock Plus 2.0]
slot.example.invalid
*.togel.example.invalid
0.0.0.0 casino.example.invalid
127.0.0.1 bet.example.invalid # trailing comment
||ads.example.invalid^
||page-only.example.invalid^$domain=news.example.invalid
||path.example.invalid/banner/
@@||allowed.example.invalid^
example.invalid##.banner
local=/dnsmasq.example.invalid/
slot.example.invalid
not a host line
192.168.0.1
"""


class CandidateTests(unittest.TestCase):
    def test_parses_supported_formats(self):
        hosts = list(iter_hostnames(LIST.splitlines()))
        self.assertEqual(hosts, [
            "slot.example.invalid",
            "togel.example.invalid",
            "casino.example.invalid",
            "bet.example.invalid",
            "ads.example.invalid",
            "dnsmasq.example.invalid",
        ])

    def test_skips_cosmetic_exception_and_path_rules(self):
        for line in ["@@||a.invalid^", "a.invalid##.ad", "||a.invalid/x/", "/regex/", "||a.invalid^$domain=b.invalid"]:
            self.assertIsNone(parse_list_line(line), line)

    def test_import_is_offline_unlabelled_and_valid(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "list.txt"
            path.write_text(LIST)
            sha = sha256_file(path)

            def no_network(*args, **kwargs):
                raise AssertionError("candidate import must not open sockets")

            with mock.patch.object(socket, "socket", no_network), \
                 mock.patch.object(socket, "getaddrinfo", no_network), \
                 mock.patch.object(socket, "create_connection", no_network):
                records = list(import_candidates(path, source=SOURCE, sha256=sha, collected_at="2026-12-11"))

        self.assertEqual(len(records), 6)
        for rec in records:
            self.assertEqual(validate_record(rec), [], rec)
            self.assertIsNone(rec["label"])
            self.assertIsNone(rec["gambling_ad"])
            self.assertEqual(rec["label_status"], "unverified")
            self.assertEqual(rec["label_evidence"], "filter_candidate")
            self.assertEqual(rec["source_sha256"], sha)
            self.assertEqual(rec["source_version"], "0" * 40)
            self.assertTrue(rec["split_group"].startswith("domain:"))
            self.assertNotIn(rec["hostname"], rec["sample_id"])
        json.dumps(records)

    def test_limit(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "list.txt"
            path.write_text(LIST)
            records = list(import_candidates(path, source=SOURCE, sha256="0" * 64, collected_at="2026-12-11", limit=2))
        self.assertEqual(len(records), 2)

    def test_tld_filter_keeps_only_that_country_code(self):
        # Reserved names only (RFC 2606); "id" works the same way.
        text = "slot.example\nbet.co.example\nlookalike.notexample\ncasino.invalid\n"
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "list.txt"
            path.write_text(text)
            records = list(import_candidates(path, source=SOURCE, sha256="0" * 64,
                                             collected_at="2026-12-11", tld=".EXAMPLE"))
            limited = list(import_candidates(path, source=SOURCE, sha256="0" * 64,
                                             collected_at="2026-12-11", tld="example", limit=1))
        self.assertEqual([r["hostname"] for r in records], ["slot.example", "bet.co.example"])
        self.assertEqual(len(limited), 1)
        for rec in records:
            self.assertIn("tld_filter:example", rec["transforms"])
            self.assertEqual(validate_record(rec), [], rec)

    def test_region_is_noted_but_not_a_label(self):
        source = dict(SOURCE, region="ID")
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "list.txt"
            path.write_text("slot.example\n")
            rec = next(import_candidates(path, source=source, sha256="0" * 64, collected_at="2026-12-11"))
        self.assertIn("region ID", rec["notes"])
        self.assertIsNone(rec["label"])


if __name__ == "__main__":
    unittest.main()
