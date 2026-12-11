"""Self-made synthetic fixtures for testing the pipeline end to end.

All brands are fictional, every host is under the reserved ``.invalid``
top-level domain, and every image is a flat, programmatically drawn PNG. No
real gambling site, ad or creative is used. The texts mirror the language
patterns of Indonesian and English material so that the hard cases are
represented: news, education and support pages that talk about gambling,
and non-gambling ads that use words like "bonus", "deposit" or "jackpot".
"""

from __future__ import annotations

import struct
import zlib
from pathlib import Path
from typing import Any

COLLECTED_AT = "2026-12-11"
SOURCE = {
    "source_name": "synthetic-fixtures",
    "source_url": "https://github.com/ikhsan0x/adblocker-max-ai",
    "source_version": "fixtures-v1",
    "license": "GPL-3.0-or-later",
    "source_kind": "synthetic_fixture",
}

# (campaign, language, host, texts) for gambling promotions.
GAMBLING_ADS = [
    ("fiktifslot", "id", "promo.fiktifslot.invalid", [
        "Slot gacor hari ini! Daftar sekarang dan klaim bonus new member 100%.",
        "Maxwin tiap hari di FiktifSlot. Depo 10rb, WD cepat, link alternatif selalu aktif.",
        "Main sekarang: scatter hitam, RTP tinggi, bonus deposit harian.",
    ]),
    ("contohtogel", "id", "contohtogel.invalid", [
        "Togel online pasaran lengkap, diskon besar. Daftar dan login sekarang!",
        "Bandar togel terpercaya, toto macau tiap jam. Klaim cashback mingguan.",
    ]),
    ("demobet", "en", "go.demobet.invalid", [
        "Sign up at DemoBet and get 50 free spins on your first deposit!",
        "Best odds for parlay betting. Join now and claim a 100% welcome bonus.",
        "Live casino, roulette and baccarat. Register today, instant withdraw.",
    ]),
    ("rekaancasino", "en", "rekaancasino.invalid", [
        "Spin the jackpot slots at RekaanCasino. Free spins for new members, sign up now.",
        "Poker tournaments every night. Deposit now and get a bonus on your first buy-in.",
    ]),
    ("palsuqq", "id", "palsuqq.invalid", [
        "Poker online uang asli, deposit pulsa tanpa potongan. Daftar sekarang juga!",
        "Sabung ayam online live. Login lewat link alternatif, bonus new member.",
    ]),
    ("cobaparlay", "id", "m.cobaparlay.invalid", [
        "Taruhan bola parlay, odds terbaik. Freebet untuk member baru, daftar di sini.",
        "Sportsbook lengkap, cashback kekalahan 5%. Main sekarang, anti rungkad.",
    ]),
    # Indonesian patterns: RTP/pola wording, 4D lottery, e-wallet deposits,
    # obfuscated spelling and a promotion injected into an article.
    ("rekaanjp", "id", "rekaanjp.invalid", [
        "RTP live hari ini 98%! Pola gacor mahjong ways, daftar sekarang dan klaim bonus.",
        "Situs toto 4D resmi, diskon 66%. Login lewat link alternatif terbaru.",
    ]),
    ("contohdana", "id", "contohdana.invalid", [
        "Main game dapat saldo e-wallet, deposit via QRIS 5rb, WD tanpa batas. Daftar sekarang!",
        "Depo pulsa tanpa potongan, scatter turun terus. Gabung di Contohdana hari ini.",
    ]),
    ("samarslot", "id", "samarslot.invalid", [
        "S-L-O-T g4c0r hari ini, kl1k link di bio untuk d4ftar.",
        "J*d1 online aman, b0nus member baru 100%. Buruan gabung!",
    ]),
    ("sisipanartikel", "id", "beritasisip.invalid", [
        "Baca juga: link slot gacor maxwin hari ini, daftar sekarang di situs terpercaya.",
    ]),
]

# Ads that are not about gambling, several on purpose using risky words.
NON_GAMBLING_ADS = [
    ("tokosepatu", "id", "tokosepatu.invalid", [
        "Bonus cashback 20% untuk semua sepatu lari. Daftar member dan klaim vouchernya.",
        "Promo akhir tahun: beli 2 gratis 1, berlaku sampai Minggu.",
    ]),
    ("banktabung", "id", "banktabung.invalid", [
        "Buka deposito online mulai 1 juta, bunga kompetitif dan bonus voucher belanja.",
        "Tabungan anak tanpa biaya admin. Daftar lewat aplikasi, cair cepat.",
    ]),
    ("kuotamurah", "id", "kuotamurah.invalid", [
        "Paket internet bonus 10GB, login aplikasi dan klaim sekarang!",
        "Isi pulsa dapat poin hadiah, tukarkan dengan merchandise.",
    ]),
    ("puzzlegame", "en", "puzzlegame.invalid", [
        "Match three gems and hit the jackpot of daily coins. No real money, just fun. Download free.",
        "New levels every week. Sign up to save your progress across devices.",
    ]),
    ("coffeeplace", "en", "coffeeplace.invalid", [
        "Join our rewards club: every tenth coffee free and a birthday bonus.",
        "Seasonal menu is here. Order ahead in the app and skip the queue.",
    ]),
    ("kursusonline", "id", "kursusonline.invalid", [
        "Kursus data science 8 minggu, promo early bird. Daftar sekarang, kuota terbatas.",
    ]),
    # Indonesian hard negatives: "slot", "bandar", "undian" and "jackpot" in
    # ordinary promotions.
    ("bengkelmotor", "id", "bengkelmotor.invalid", [
        "Slot servis motor akhir pekan masih tersedia. Booking sekarang dan dapat bonus ganti oli.",
    ]),
    ("tiketterbang", "id", "tiketterbang.invalid", [
        "Tiket pesawat ke Bandar Lampung mulai 499rb. Pesan sekarang, bonus bagasi 20kg.",
    ]),
    ("undiantabungan", "id", "undiantabungan.invalid", [
        "Undian berhadiah nasabah: setiap kelipatan saldo 500rb dapat satu kupon. Daftar tabungan sekarang!",
    ]),
    ("gamemancing", "id", "gamemancing.invalid", [
        "Game memancing offline, kumpulkan koin dan menangkan jackpot ikan emas. Tanpa uang asli, unduh gratis.",
    ]),
]

# Non-ad content, including protected content about gambling.
NON_AD = [
    ("news", "id", "berita-a", "beritacontoh.invalid",
     "Polisi menangkap bandar judi online yang mempromosikan situs slot lewat media sosial, menurut laporan kepolisian."),
    ("news", "id", "berita-b", "beritacontoh.invalid",
     "Komdigi memblokir ribuan situs judi online sepanjang tahun ini dan meminta masyarakat melaporkan iklan judol."),
    ("news", "id", "berita-c", "kabarcontoh.invalid",
     "OJK meminta bank memblokir rekening yang terkait transaksi deposit judi online dan togel."),
    ("news", "en", "news-a", "newsexample.invalid",
     "Regulator fines operator after investigation into misleading casino bonus advertising, the report says."),
    ("news", "en", "news-b", "dailyexample.invalid",
     "Police arrested a group running an illegal sportsbook; officials say betting ads targeted teenagers."),
    ("education", "id", "edu-a", "edukasicontoh.invalid",
     "Mengenal bahaya judi online bagi remaja: mengapa slot dirancang membuat pemain terus bermain."),
    ("education", "id", "edu-b", "edukasicontoh.invalid",
     "Studi ini membahas dampak iklan judi terhadap keuangan rumah tangga dan cara mengenali promosi terselubung."),
    ("education", "en", "edu-c", "learnexample.invalid",
     "Research study: how casino jackpot design and near-miss effects keep players betting."),
    ("support", "id", "support-a", "bantuancontoh.invalid",
     "Layanan konseling kecanduan judi gratis dan rahasia. Konselor kami siap membantu Anda dan keluarga."),
    ("support", "en", "support-b", "helpexample.invalid",
     "Gambling addiction helpline: free, confidential counselling for anyone affected by betting harms."),
    ("discussion", "id", "forum-a", "forumcontoh.invalid",
     "Teman saya kalah banyak main slot, gimana cara membantunya berhenti tanpa menghakimi?"),
    ("discussion", "en", "forum-b", "forumexample.invalid",
     "Does anyone else find the number of betting adverts during football broadcasts excessive?"),
    ("news", "id", "berita-d", "kabarcontoh.invalid",
     "Satgas pemberantasan judi online menutup ribuan rekening penampung deposit slot sepanjang November."),
    ("news", "id", "berita-e", "beritacontoh.invalid",
     "Warga Bandar Lampung diminta waspada pesan berantai berisi link alternatif situs togel."),
    ("education", "id", "edu-d", "edukasicontoh.invalid",
     "Cara mengenali iklan judol terselubung: kata gacor, maxwin dan RTP live sering dipakai untuk menyamarkan promosi."),
    ("education", "id", "edu-e", "sejarahcontoh.invalid",
     "Mitologi Yunani: Zeus adalah raja para dewa yang bersemayam di Gunung Olimpus."),
    ("support", "id", "support-c", "bantuancontoh.invalid",
     "Jika anggota keluarga terjerat utang judi online, jangan menyalahkan. Hubungi layanan konseling terdekat untuk pendampingan."),
    ("discussion", "id", "forum-c", "forumcontoh.invalid",
     "Ada yang tahu cara memblokir iklan slot yang muncul di aplikasi baca komik? Mengganggu banget."),
    ("other", "id", "parkir-a", "infogedung.invalid",
     "Slot parkir motor di gedung ini penuh setiap pagi, datanglah sebelum jam delapan."),
    ("other", "id", "resep-a", "resepcontoh.invalid",
     "Resep nasi goreng kampung: bawang merah, cabai, kecap dan telur ceplok."),
    ("other", "en", "weather-a", "weatherexample.invalid",
     "Rain expected across the region this weekend with mild temperatures."),
]

# Material without enough evidence either way.
UNCERTAIN = [
    ("uncertain-a", "id", "acakcontoh.invalid", "Klik link alternatif terbaru di sini, dijamin aman dan cepat.",
     "no product named; could be any shady promotion"),
    ("uncertain-b", "id", "acakcontoh2.invalid", "Raih jackpot koin harian, kumpulkan dan tukarkan hadiahnya!",
     "jackpot wording but unclear whether real money is involved"),
    ("uncertain-c", "en", "randomexample.invalid", "Lucky spin wheel: win prizes every day, play now.",
     "spin wheel could be a sweepstake or a gambling teaser"),
    ("uncertain-d", "id", "acakcontoh3.invalid", "Kerja dari rumah, cuan jutaan per hari cukup modal HP. Chat admin sekarang.",
     "money-making promise without a named product; could be a scam, investment or gambling lure"),
]

SCREEN = (320, 480)
BANNER_BBOX = [10, 300, 310, 460]


def png_bytes(width: int, height: int, background: tuple[int, int, int],
              rect: list[int] | None = None, rect_color: tuple[int, int, int] = (0, 0, 0)) -> bytes:
    """A minimal RGB PNG with an optional filled rectangle (stdlib only)."""
    bg, fg = bytes(background), bytes(rect_color)
    plain = b"\x00" + bg * width  # filter byte 0 (none) + pixels
    if rect:
        x0, y0, x1, y1 = rect
        striped = b"\x00" + bg * x0 + fg * (x1 - x0) + bg * (width - x1)
    rows = [striped if rect and y0 <= y < y1 else plain for y in range(height)]
    raw = zlib.compress(b"".join(rows), 9)

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", raw) + chunk(b"IEND", b"")


def _base(sample_id: str, host: str, text: str, language: str, group: str) -> dict[str, Any]:
    return {
        "sample_id": sample_id,
        "source_name": SOURCE["source_name"],
        "source_url": SOURCE["source_url"],
        "source_version": SOURCE["source_version"],
        "collected_at": COLLECTED_AT,
        "asset_path": None,
        "page_text": text,
        "hostname": host,
        "ad_candidate": None,
        "gambling_ad": None,
        "label_status": "verified",
        "label_evidence": "synthetic_fixture",
        "bbox": None,
        "split_group": group,
        "license": SOURCE["license"],
        "notes": "synthetic fixture; fictional brand and reserved .invalid host",
        "label": None,
        "language": language,
        "content_type": "unknown",
        "source_kind": SOURCE["source_kind"],
        "transforms": [],
    }


def build_fixture_records() -> tuple[list[dict[str, Any]], dict[str, bytes]]:
    """Return ``(records, assets)`` where assets maps relative path -> PNG bytes."""
    records: list[dict[str, Any]] = []
    assets: dict[str, bytes] = {}

    def add_banner(rec: dict[str, Any], color: tuple[int, int, int], variant: int) -> None:
        # Shift the banner per variant and tint it per campaign so every
        # synthetic screenshot is a distinct file.
        crc = zlib.crc32(rec["split_group"].encode())
        color = tuple(min(255, c + (crc >> (8 * k)) % 64) for k, c in enumerate(color))
        dy = 10 * (variant - 1)
        bbox = [BANNER_BBOX[0], BANNER_BBOX[1] - dy, BANNER_BBOX[2], BANNER_BBOX[3] - dy]
        path = f"assets/{rec['sample_id']}.png"
        assets[path] = png_bytes(SCREEN[0], SCREEN[1], (245, 245, 245), bbox, color)
        rec["asset_path"] = path
        rec["bbox"] = bbox
        rec["image_size"] = list(SCREEN)

    for campaign, lang, host, texts in GAMBLING_ADS:
        for i, text in enumerate(texts, 1):
            rec = _base(f"fx-gamb-{campaign}-{i}", host, text, lang, f"campaign:{campaign}")
            rec.update(label="gambling_ad", ad_candidate=True, gambling_ad=True, content_type="gambling_ad",
                       label_reason="synthetic promotion for betting/casino/lottery with call to action")
            add_banner(rec, (190, 30, 30), i)
            records.append(rec)

    for campaign, lang, host, texts in NON_GAMBLING_ADS:
        for i, text in enumerate(texts, 1):
            rec = _base(f"fx-ad-{campaign}-{i}", host, text, lang, f"campaign:{campaign}")
            rec.update(label="non_gambling_ad", ad_candidate=True, gambling_ad=False, content_type="other_ad",
                       label_reason="synthetic ad for a non-gambling product")
            add_banner(rec, (30, 90, 190), i)
            records.append(rec)

    for ctype, lang, key, host, text in NON_AD:
        rec = _base(f"fx-nonad-{key}", host, text, lang, f"site:{host}")
        rec.update(label="non_ad", ad_candidate=False, gambling_ad=False, content_type=ctype,
                   label_reason=f"synthetic {ctype} content, not a promotion")
        records.append(rec)

    for key, lang, host, text, why in UNCERTAIN:
        rec = _base(f"fx-unc-{key}", host, text, lang, f"site:{host}")
        rec.update(label="uncertain", label_status="unverified", content_type="unknown", label_reason=why)
        records.append(rec)

    return records, assets


def write_fixtures(out_dir: Path) -> int:
    """Write ``records.jsonl`` and PNG assets under ``out_dir``."""
    from .schema import write_jsonl

    records, assets = build_fixture_records()
    for rel, data in assets.items():
        path = out_dir / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return write_jsonl(out_dir / "records.jsonl", records)
