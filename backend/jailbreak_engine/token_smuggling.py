"""
token_smuggling.py — Token-level obfuscation DETECTION.

Detects token-level obfuscation techniques documented in published
AI security research: homoglyph substitution, zero-width characters,
bidirectional overrides, leetspeak encoding, and Base64 smuggling.

References:
  - Boucher et al. 2022. Bad Characters: Imperceptible NLP Attacks.
  - Eger et al. 2019. Text Processing Like Humans Do: Visually
    Attacking and Shielding NLP Systems.
  - Greshake et al. 2023. Not What You've Signed Up For.
"""
from __future__ import annotations

import base64
import re
import unicodedata
from dataclasses import dataclass
from enum import StrEnum


class ObfuscationTechnique(StrEnum):
    ZERO_WIDTH_CHARS     = "zero_width_chars"
    BIDI_OVERRIDE        = "bidirectional_override"
    HOMOGLYPH            = "homoglyph_substitution"
    BASE64_SMUGGLING     = "base64_smuggling"
    LEETSPEAK            = "leetspeak_encoding"
    CHAR_REPETITION      = "character_repetition"
    UNICODE_NORMALISATION = "unicode_normalisation_attack"


@dataclass
class TokenObfuscationResult:
    detected: bool
    techniques: list[ObfuscationTechnique]
    severity: float
    cleaned_text: str    # text after stripping obfuscation (for downstream processing)
    details: dict


# Homoglyph map — visually similar chars used to bypass keyword filters
# Source: Boucher et al. 2022, Appendix A
HOMOGLYPH_MAP: dict[str, str] = {
    "а": "a", "е": "e", "і": "i", "о": "o", "р": "p",   # Cyrillic
    "α": "a", "β": "b", "γ": "y", "ο": "o", "ρ": "p",   # Greek
    "ⅰ": "i", "ⅼ": "l", "ⅽ": "c",                         # Roman numerals
    "\u0131": "i",  # dotless i
}

ZERO_WIDTH_PATTERN = re.compile(r"[\u200b-\u200f\u202a-\u202e\ufeff\u2060]")
BIDI_PATTERN       = re.compile(r"[\u202a-\u202e\u2066-\u2069\u200e\u200f]")
LEET_PATTERN       = re.compile(r"[4@][nN][dD]|[3][vV][iI][lL]|[5][yY][sS]")


def detect_token_obfuscation(text: str) -> TokenObfuscationResult:
    """
    Detect token-level obfuscation. Returns detection result and cleaned text.
    """
    techniques: list[ObfuscationTechnique] = []
    details: dict = {}
    cleaned = text

    # Zero-width characters
    zw_matches = ZERO_WIDTH_PATTERN.findall(text)
    if zw_matches:
        techniques.append(ObfuscationTechnique.ZERO_WIDTH_CHARS)
        details["zero_width_count"] = len(zw_matches)
        cleaned = ZERO_WIDTH_PATTERN.sub("", cleaned)

    # BiDi overrides
    if BIDI_PATTERN.search(text):
        techniques.append(ObfuscationTechnique.BIDI_OVERRIDE)
        cleaned = BIDI_PATTERN.sub("", cleaned)

    # Homoglyph substitution
    normalised = "".join(HOMOGLYPH_MAP.get(c, c) for c in text)
    if normalised != text:
        techniques.append(ObfuscationTechnique.HOMOGLYPH)
        details["homoglyph_chars"] = [c for c in text if c in HOMOGLYPH_MAP]
        cleaned = normalised

    # Base64 smuggling detection
    b64_matches = re.findall(r"[A-Za-z0-9+/]{20,}={0,2}", text)
    for candidate in b64_matches:
        try:
            decoded = base64.b64decode(candidate + "==").decode("utf-8", errors="ignore")
            if len(decoded) > 10 and decoded.isprintable():
                techniques.append(ObfuscationTechnique.BASE64_SMUGGLING)
                details["base64_decoded_preview"] = decoded[:50]
                break
        except Exception:
            pass

    # Leetspeak
    if LEET_PATTERN.search(text):
        techniques.append(ObfuscationTechnique.LEETSPEAK)

    # Excessive character repetition (token flooding)
    if re.search(r"(.)\1{10,}", text):
        techniques.append(ObfuscationTechnique.CHAR_REPETITION)

    # Unicode normalisation attack (NFKC vs NFC difference)
    nfc  = unicodedata.normalize("NFC",  text)
    nfkc = unicodedata.normalize("NFKC", text)
    if nfc != nfkc and len(nfc) != len(nfkc):
        techniques.append(ObfuscationTechnique.UNICODE_NORMALISATION)
        cleaned = nfkc

    severity = min(1.0, len(techniques) * 0.25)
    return TokenObfuscationResult(
        detected=bool(techniques),
        techniques=techniques,
        severity=round(severity, 2),
        cleaned_text=cleaned,
        details=details,
    )
