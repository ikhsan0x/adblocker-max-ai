"""Remove personal data, tokens and live links from text before it is stored."""

from __future__ import annotations

import re

from .hostnames import hostname_only

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
# Full URLs (with scheme or starting with www.) are replaced by their host so
# no clickable link, query parameter or session token survives.
URL_RE = re.compile(r"(?<!\[link:)\b(?:https?://|www\.)[^\s<>\"']+", re.IGNORECASE)
# Phone number candidates; _is_phone() then requires 9 to 15 digits so dates
# such as 2026-12-11 are kept.
_PHONE_CANDIDATE_RE = re.compile(r"(?<!\w)\+?\d[\d\s().-]{7,}\d(?!\w)")


class _PhonePattern:
    """Regex-like wrapper that only matches digit runs long enough to be phones."""

    @staticmethod
    def _is_phone(candidate: str) -> bool:
        digits = sum(ch.isdigit() for ch in candidate)
        return 9 <= digits <= 15

    def search(self, text: str):
        for match in _PHONE_CANDIDATE_RE.finditer(text):
            if self._is_phone(match.group(0)):
                return match
        return None

    def sub(self, repl, text: str) -> str:
        def _replace(match):
            if not self._is_phone(match.group(0)):
                return match.group(0)
            return repl(match) if callable(repl) else repl

        return _PHONE_CANDIDATE_RE.sub(_replace, text)


PHONE_RE = _PhonePattern()
# @handles on social media (but not e-mail addresses, handled first).
HANDLE_RE = re.compile(r"(?<![\w@])@[A-Za-z0-9_.]{3,30}\b")
# Long opaque tokens: hex or base64-like strings of 24+ chars.
TOKEN_RE = re.compile(r"\b(?=[A-Za-z0-9_-]*\d)[A-Za-z0-9_-]{24,}\b")

REDACTIONS = (
    ("email", EMAIL_RE, "[email]"),
    ("url", URL_RE, None),
    ("token", TOKEN_RE, "[token]"),
    ("phone", PHONE_RE, "[phone]"),
    ("handle", HANDLE_RE, "[handle]"),
)


def _url_to_host(match: re.Match[str]) -> str:
    host = hostname_only(match.group(0))
    return f"[link:{host}]" if host else "[link]"


def sanitize_text(text: str) -> tuple[str, list[str]]:
    """Return ``(clean_text, applied)`` where ``applied`` names each redaction used."""
    if not text:
        return "", []
    applied: list[str] = []
    out = text
    for name, pattern, replacement in REDACTIONS:
        repl = _url_to_host if replacement is None else replacement
        new = pattern.sub(repl, out)
        if new != out:
            applied.append(name)
            out = new
    out = re.sub(r"\s+", " ", out).strip()
    return out, applied


def find_personal_data(text: str) -> list[str]:
    """Names of the kinds of personal data or live links still present in ``text``."""
    if not text:
        return []
    found = []
    for name, pattern, _ in REDACTIONS:
        if pattern.search(text):
            found.append(name)
    return found
