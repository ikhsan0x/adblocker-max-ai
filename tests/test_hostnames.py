import unittest

from adblock_dataset.hostnames import hostname_only, is_valid_hostname, registrable_domain, strip_url


class HostnameTests(unittest.TestCase):
    def test_strips_scheme_path_query_port_and_case(self):
        self.assertEqual(hostname_only("HTTPS://Promo.Example.Invalid:8443/a/b?ref=123&sid=x#top"), "promo.example.invalid")
        self.assertEqual(hostname_only("example.invalid/path?x=1"), "example.invalid")
        self.assertEqual(hostname_only("user:pass@example.invalid"), "example.invalid")
        self.assertEqual(hostname_only("example.invalid."), "example.invalid")

    def test_rejects_non_hostnames(self):
        for value in ["", "   ", "localhost", "192.168.1.10", "http://[::1]/", "exa mple.invalid", "-bad.invalid", None]:
            self.assertIsNone(hostname_only(value), value)

    def test_idn_becomes_punycode(self):
        self.assertEqual(hostname_only("bücher.example"), "xn--bcher-kva.example")

    def test_valid_hostname(self):
        self.assertTrue(is_valid_hostname("a.b.example.co.id"))
        self.assertFalse(is_valid_hostname("Example.invalid"))
        self.assertFalse(is_valid_hostname("example.123"))

    def test_registrable_domain(self):
        self.assertEqual(registrable_domain("a.b.example.co.id"), "example.co.id")
        self.assertEqual(registrable_domain("m.cobaparlay.invalid"), "cobaparlay.invalid")
        self.assertEqual(registrable_domain("example.invalid"), "example.invalid")

    def test_strip_url_drops_query(self):
        self.assertEqual(strip_url("https://x.example.invalid/p?token=abc#f"), "https://x.example.invalid/p")
        self.assertIsNone(strip_url("javascript:alert(1)"))


if __name__ == "__main__":
    unittest.main()
