"""A transparent keyword baseline, used to exercise the evaluation pipeline.

It is not the production model. It exists so the evaluation (and its
false-positive checks on news, education and support content) can run end to
end before a trained model exists, and so a trained model has something to
beat.

Two modes:

* ``naive``: any gambling term counts. Expected to block news and support
  pages, which is exactly the failure the evaluation must catch.
* ``promo``: a gambling term must appear together with a promotional cue
  (sign up, deposit, bonus claim, "link alternatif", ...) and without a
  clear news, education or support context.
"""

from __future__ import annotations

import re

# Strong Indonesian and English gambling terms. Word boundaries matter: the
# Zagi et al. (2025) measurement found plain "bet" matched words like "between".
GAMBLING_TERMS = (
    r"judi", r"judol", r"slot(?:\s*online)?", r"gacor", r"maxwin", r"togel", r"toto(?:\s*macau)?",
    # "Bandar Lampung", "bandar udara" (airport) and "Bandar Seri Begawan" are places.
    r"bandar(?!\s*(?:lampung|udara|seri))", r"kasino", r"casino", r"taruhan", r"betting", r"sportsbook", r"poker",
    r"jackpot", r"scatter", r"rtp", r"zeus", r"parlay", r"sabung", r"roulette", r"baccarat",
)
PROMO_CUES = (
    r"daftar", r"deposit", r"depo", r"wd", r"withdraw", r"klaim", r"bonus(?:\s*new\s*member)?",
    r"link\s*alternatif", r"login", r"main\s*sekarang", r"sign\s*up", r"register", r"free\s*spins?",
    r"join\s*now", r"promo", r"cashback", r"freebet", r"new\s*member", r"anti\s*rungkad",
)
CONTEXT_CUES = (
    r"polisi", r"ditangkap", r"tangkap", r"blokir", r"kominfo", r"komdigi", r"ojk", r"satgas",
    r"bahaya", r"dampak", r"kecanduan", r"konseling", r"rehabilitasi", r"penelitian", r"studi",
    r"berita", r"melaporkan", r"arrested", r"police", r"regulator", r"addiction", r"helpline",
    r"research", r"study", r"report(?:ed|s)?", r"counsel+ing", r"awareness", r"pemberantasan",
    r"waspada", r"mengimbau", r"imbauan", r"hati-hati", r"modus", r"penipuan",
)


def _compile(words: tuple[str, ...]) -> re.Pattern[str]:
    return re.compile(r"(?<![a-z0-9])(?:" + "|".join(words) + r")(?![a-z0-9])", re.IGNORECASE)


_GAMBLING = _compile(GAMBLING_TERMS)
_PROMO = _compile(PROMO_CUES)
_CONTEXT = _compile(CONTEXT_CUES)


def score(text: str, mode: str = "promo") -> tuple[bool, float]:
    """Return ``(is_gambling_ad, score)`` for a piece of visible text."""
    text = text or ""
    g = len(_GAMBLING.findall(text))
    if mode == "naive":
        return g > 0, float(g)
    p = len(_PROMO.findall(text))
    c = len(_CONTEXT.findall(text))
    s = g * 1.0 + p * 0.5 - c * 1.5
    return (g > 0 and p > 0 and s >= 1.5), s
