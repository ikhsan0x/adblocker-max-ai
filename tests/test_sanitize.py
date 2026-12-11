import unittest

from adblock_dataset.sanitize import find_personal_data, sanitize_text


class SanitizeTests(unittest.TestCase):
    def test_redacts_personal_data_and_links(self):
        raw = ("Hubungi 0812-3456-7890 atau +62 21 555 0199, email nama.saya@mail.example, "
               "buka https://x.example.invalid/p?ref=abc&sid=9f8e7d6c5b4a3f2e1d0c9b8a7f6e "
               "atau www.contoh.invalid/promo, follow @promo_user")
        clean, applied = sanitize_text(raw)
        self.assertNotIn("0812", clean)
        self.assertNotIn("@mail", clean)
        self.assertNotIn("https://", clean)
        self.assertNotIn("sid=", clean)
        self.assertNotIn("@promo_user", clean)
        self.assertIn("[link:x.example.invalid]", clean)
        self.assertIn("[link:www.contoh.invalid]", clean)
        self.assertEqual(set(applied), {"email", "url", "phone", "handle"})
        self.assertEqual(find_personal_data(clean), [])

    def test_keeps_dates_prices_and_plain_text(self):
        text = "Promo sampai 2026-12-11, deposit 10rb, bonus 100%."
        clean, applied = sanitize_text(text)
        self.assertEqual(clean, text)
        self.assertEqual(applied, [])

    def test_redacts_opaque_tokens(self):
        clean, applied = sanitize_text("kode a1b2c3d4e5f6a7b8c9d0e1f2a3b4")
        self.assertIn("[token]", clean)
        self.assertIn("token", applied)


if __name__ == "__main__":
    unittest.main()
