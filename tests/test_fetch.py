import hashlib
import io
import tempfile
import unittest
import urllib.request
from pathlib import Path

from adblock_dataset import fetch

SRC = {
    "name": "demo",
    "repo": "example/lists",
    "commit": "a" * 40,
    "path": "gambling.txt",
}


class _Resp(io.BytesIO):
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class _Opener:
    def __init__(self, body: bytes):
        self.body = body
        self.urls = []

    def open(self, req, timeout=None):
        self.urls.append(req.full_url)
        return _Resp(self.body)


class FetchTests(unittest.TestCase):
    def test_url_is_pinned_and_allowlisted(self):
        self.assertEqual(
            fetch.raw_url(SRC),
            "https://raw.githubusercontent.com/example/lists/" + "a" * 40 + "/gambling.txt",
        )
        with self.assertRaises(fetch.FetchError):
            fetch.raw_url(dict(SRC, commit="main"))
        for bad in ["https://casino.example.invalid/list.txt", "http://raw.githubusercontent.com/x",
                    "https://raw.githubusercontent.com/x?y=1"]:
            with self.assertRaises(fetch.FetchError):
                fetch.check_url(bad)

    def test_download_records_checksum(self):
        body = b"slot.example.invalid\n"
        opener = _Opener(body)
        with tempfile.TemporaryDirectory() as d:
            entry = fetch.download(SRC, Path(d), opener=opener)
            self.assertEqual(entry["sha256"], hashlib.sha256(body).hexdigest())
            self.assertEqual(entry["bytes"], len(body))
            self.assertEqual(Path(entry["local_path"]).read_bytes(), body)
        self.assertEqual(opener.urls, [fetch.raw_url(SRC)])

    def test_size_cap(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(fetch.FetchError):
                fetch.download(SRC, Path(d), opener=_Opener(b"x" * 100), max_bytes=10)

    def test_redirects_are_refused(self):
        handler = fetch._NoRedirect()
        req = urllib.request.Request(fetch.raw_url(SRC))
        with self.assertRaises(fetch.FetchError):
            handler.redirect_request(req, None, 302, "Found", {}, "https://elsewhere.invalid/")

    def test_committed_sources_are_pinned(self):
        root = Path(__file__).resolve().parent.parent
        for src in fetch.load_sources(root / "dataset" / "sources.json"):
            fetch.check_url(fetch.raw_url(src))
            self.assertIn(src["kind"], ("dns_blocklist", "filter_list"))
            self.assertTrue(src["license"])


if __name__ == "__main__":
    unittest.main()
