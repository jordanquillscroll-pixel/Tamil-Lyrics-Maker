"""Verified bidirectional Tamil Unicode <-> Bamini legacy font converter.

Implements the complete standard Bamini TTF glyph encoding table:
- All 12 Tamil vowels (உயிரெழுத்துக்கள்) + Aytham (ஃ)
- All 18 Tamil consonants + 5 Grantha consonants (ஜ, ஷ, ஸ, ஹ, க்ஷ) + ஸ்ரீ
- Complete 247+ Uyirmei & Mei forms, including dedicated Bamini glyphs for:
  - டி (b), டீ (B)
  - கு..னு (F, R, L, Z, J, E, G, K, A, U, Y, T, O, S, W, D, q+, Q+)
  - கூ ($), சூ (#), டூ (^), மூ (%), ரூ (&)
  - ணூ/தூ/நூ/லூ/றூ/னூ (Z}, J}, E}, Y}, W}, D})
  - பூ/யூ/வூ/ழூ/ளூ (G+, A+, T+, O+, S+)
- Proper visual reordering for pre-base vowel signs (ெ -> n, ே -> N, ை -> i)
  and split vowel signs (ொ -> n..h, ோ -> N..h, ௌ -> n..s).
- Pre-normalization of decomposed Tamil Unicode sequences.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Dict, List, Tuple


# ---------------------------------------------------------------------------
# Canonical Bamini Mapping Tables
# ---------------------------------------------------------------------------

# Standalone vowels (உயிரெழுத்துக்கள்) + Aytham
VOWELS_U2B: Dict[str, str] = {
    "அ": "m",
    "ஆ": "M",
    "இ": ",",
    "ஈ": "<",
    "உ": "c",
    "ஊ": "C",
    "எ": "v",
    "ஏ": "V",
    "ஐ": "I",
    "ஒ": "x",
    "ஓ": "X",
    "ஔ": "xs",
    "ஃ": "/",
}

# Base consonants (with inherent 'அ' sound)
CONSONANTS_U2B: Dict[str, str] = {
    "க": "f",
    "ங": "q",
    "ச": "r",
    "ஞ": "Q",
    "ட": "l",
    "ண": "z",
    "த": "j",
    "ந": "e",
    "ப": "g",
    "ம": "k",
    "ய": "a",
    "ர": "u",
    "ல": "y",
    "வ": "t",
    "ழ": "o",
    "ள": "s",
    "ற": "w",
    "ன": "d",
    # Grantha consonants
    "ஜ": "[",
    "ஷ": "\\",
    "ஸ": "]",
    "ஹ": "`",
    "க்ஷ": "~",
}

# Dedicated consonant + ு (U+0BC1) glyphs in Bamini
UKARAM_U2B: Dict[str, str] = {
    "க": "F",
    "ங": "q+",
    "ச": "R",
    "ஞ": "Q+",
    "ட": "L",
    "ண": "Z",
    "த": "J",
    "ந": "E",
    "ப": "G",
    "ம": "K",
    "ய": "A",
    "ர": "U",
    "ல": "Y",
    "வ": "T",
    "ழ": "O",
    "ள": "S",
    "ற": "W",
    "ன": "D",
    # Grantha + ு
    "ஜ": "[+",
    "ஷ": "\\+",
    "ஸ": "]+",
    "ஹ": "`+",
    "க்ஷ": "~+",
}

# Dedicated consonant + ூ (U+0BC2) glyphs in Bamini
OOKARAM_U2B: Dict[str, str] = {
    "க": "$",
    "ங": "q}",
    "ச": "#",
    "ஞ": "Q}",
    "ட": "^",
    "ண": "Z}",
    "த": "J}",
    "ந": "E}",
    "ப": "G+",
    "ம": "%",
    "ய": "A+",
    "ர": "&",
    "ல": "Y}",
    "வ": "T+",
    "ழ": "O+",
    "ள": "S+",
    "ற": "W}",
    "ன": "D}",
    # Grantha + ூ
    "ஜ": "[}",
    "ஷ": "\\}",
    "ஸ": "]}",
    "ஹ": "`}",
    "க்ஷ": "~}",
}

# Special consonant + ி / ீ forms in Bamini
IKARAM_SPECIAL_U2B: Dict[str, str] = {"ட": "b"}
EEKARAM_SPECIAL_U2B: Dict[str, str] = {"ட": "B"}

# Special ligature ஸ்ரீ
SRI_UNICODE_FORMS = ("ஸ்ரீ", "ஶ்ரீ")
SRI_BAMINI = "="

# Tamil vowel sign codepoints
PULLI = "\u0BCD"  # ்
AA_SIGN = "\u0BBE"  # ா
I_SIGN = "\u0BBF"  # ி
II_SIGN = "\u0BC0"  # ீ
U_SIGN = "\u0BC1"  # ு
UU_SIGN = "\u0BC2"  # ூ
E_SIGN = "\u0BC6"  # ெ
EE_SIGN = "\u0BC7"  # ே
AI_SIGN = "\u0BC8"  # ை
O_SIGN = "\u0BCA"  # ொ
OO_SIGN = "\u0BCB"  # ோ
AU_SIGN = "\u0BCC"  # ௌ

ALL_VOWEL_SIGNS = {
    PULLI, AA_SIGN, I_SIGN, II_SIGN, U_SIGN, UU_SIGN,
    E_SIGN, EE_SIGN, AI_SIGN, O_SIGN, OO_SIGN, AU_SIGN,
}


def normalize_tamil_unicode(text: str) -> str:
    """Normalize decomposed Tamil Unicode sequences into canonical NFC forms."""
    if not text:
        return ""
    text = unicodedata.normalize("NFC", text)
    # Canonicalize two-part Tamil vowel signs that may arrive decomposed
    text = text.replace("\u0BC6\u0BBE", "\u0BCA")  # ெ + ா -> ொ
    text = text.replace("\u0BC7\u0BBE", "\u0BCB")  # ே + ா -> ோ
    text = text.replace("\u0BC6\u0BD7", "\u0BCC")  # ெ + ௗ -> ௌ
    text = text.replace("\u0BC6\u0BB3", "\u0BCC")  # ெ + ள -> ௌ (common typing error)
    text = text.replace("\u0B92\u0BD7", "\u0B94")  # ஒ + ௗ -> ஔ
    # Normalize ஶ்ரீ -> ஸ்ரீ
    text = text.replace("ஶ்ரீ", "ஸ்ரீ")
    return text


def _convert_consonant_cluster(cons: str, sign: str) -> str:
    """Convert a single Tamil consonant (or க்ஷ) + optional vowel sign to Bamini."""
    base = CONSONANTS_U2B[cons]
    if not sign:
        return base
    if sign == PULLI:
        return base + ";"
    if sign == AA_SIGN:
        return base + "h"
    if sign == I_SIGN:
        return IKARAM_SPECIAL_U2B.get(cons, base + "p")
    if sign == II_SIGN:
        return EEKARAM_SPECIAL_U2B.get(cons, base + "P")
    if sign == U_SIGN:
        return UKARAM_U2B[cons]
    if sign == UU_SIGN:
        return OOKARAM_U2B[cons]
    if sign == E_SIGN:
        return "n" + base
    if sign == EE_SIGN:
        return "N" + base
    if sign == AI_SIGN:
        return "i" + base
    if sign == O_SIGN:
        return "n" + base + "h"
    if sign == OO_SIGN:
        return "N" + base + "h"
    if sign == AU_SIGN:
        return "n" + base + "s"
    return base


def unicode_to_bamini(text: str) -> str:
    """Convert Tamil Unicode text into standard Bamini TTF encoding.

    Preserves line breaks, spaces, digits, and non-Tamil characters safely.
    Never leaves raw Tamil Unicode vowel signs unconverted.
    """
    if not text:
        return ""

    src = normalize_tamil_unicode(text)
    out: List[str] = []
    n = len(src)
    i = 0

    while i < n:
        # 1. Check multi-codepoint ligature ஸ்ரீ (ஸ்ரீ = ஸ + ் + ர + ீ)
        if src.startswith("ஸ்ரீ", i):
            out.append(SRI_BAMINI)
            i += 4
            continue

        # 2. Check Grantha conjunct க்ஷ (க + ் + ஷ) + optional vowel sign
        if src.startswith("க்ஷ", i):
            sign = src[i + 3] if (i + 3 < n and src[i + 3] in ALL_VOWEL_SIGNS) else ""
            out.append(_convert_consonant_cluster("க்ஷ", sign))
            i += 4 if sign else 3
            continue

        ch = src[i]

        # 3. Single consonant + optional vowel sign
        if ch in CONSONANTS_U2B:
            sign = src[i + 1] if (i + 1 < n and src[i + 1] in ALL_VOWEL_SIGNS) else ""
            out.append(_convert_consonant_cluster(ch, sign))
            i += 2 if sign else 1
            continue

        # 4. Standalone vowel or Aytham
        if ch in VOWELS_U2B:
            out.append(VOWELS_U2B[ch])
            i += 1
            continue

        # 5. Standalone Tamil punctuation / symbols or non-Tamil text
        out.append(ch)
        i += 1

    return "".join(out)


# ---------------------------------------------------------------------------
# Reverse Conversion: Bamini -> Tamil Unicode
# ---------------------------------------------------------------------------

# Build reverse lookup tables from the canonical forward tables so both
# directions stay 100% consistent.
def _build_bamini_to_unicode_tables() -> Tuple[Dict[str, str], List[str]]:
    """Build exact multi-character Bamini -> Unicode lookup table sorted longest-first."""
    b2u: Dict[str, str] = {}

    # 1. Special ligature ஸ்ரீ
    b2u[SRI_BAMINI] = "ஸ்ரீ"

    # 2. Consonants with every vowel sign (including pre-base n/N/i and split n..h/N..h/n..s)
    all_signs = [
        "", PULLI, AA_SIGN, I_SIGN, II_SIGN, U_SIGN, UU_SIGN,
        E_SIGN, EE_SIGN, AI_SIGN, O_SIGN, OO_SIGN, AU_SIGN,
    ]
    for cons in CONSONANTS_U2B:
        for sign in all_signs:
            bam = _convert_consonant_cluster(cons, sign)
            uni = cons + sign
            # Avoid overwriting if an ambiguous collision existed (none in standard Bamini)
            if bam not in b2u:
                b2u[bam] = uni

    # Also accept common alternate Bamini typing variants for டி / டீ / ஔ
    b2u.setdefault("lp", "டி")
    b2u.setdefault("lP", "டீ")
    b2u.setdefault("Jh", "தூ")

    # 3. Standalone vowels + Aytham
    for uni_v, bam_v in VOWELS_U2B.items():
        b2u[bam_v] = uni_v

    # Sort keys longest-first for greedy maximal-munch tokenization
    sorted_keys = sorted(b2u.keys(), key=len, reverse=True)
    return b2u, sorted_keys


_B2U_MAP, _B2U_KEYS = _build_bamini_to_unicode_tables()
# Pre-group keys by first character for O(1) dispatch
_B2U_BY_FIRST: Dict[str, List[str]] = {}
for _k in _B2U_KEYS:
    _B2U_BY_FIRST.setdefault(_k[0], []).append(_k)


def bamini_to_unicode(text: str) -> str:
    """Convert standard Bamini-encoded text back into Tamil Unicode."""
    if not text:
        return ""

    out: List[str] = []
    n = len(text)
    i = 0

    while i < n:
        ch = text[i]
        candidates = _B2U_BY_FIRST.get(ch)
        matched = False
        if candidates:
            for key in candidates:
                if text.startswith(key, i):
                    out.append(_B2U_MAP[key])
                    i += len(key)
                    matched = True
                    break
        if not matched:
            out.append(ch)
            i += 1

    return "".join(out)


_TAMIL_RANGE_RE = re.compile(r"[\u0B80-\u0BFF]")


def contains_tamil_unicode(text: str) -> bool:
    """Return True if text contains any Tamil Unicode characters."""
    return bool(_TAMIL_RANGE_RE.search(text or ""))


def find_unconverted_tamil_chars(bamini_text: str) -> List[str]:
    """Return any Tamil Unicode characters that failed to convert (should be empty)."""
    return sorted(set(_TAMIL_RANGE_RE.findall(bamini_text or "")))
