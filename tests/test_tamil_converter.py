"""Tests for verified bidirectional Tamil Unicode <-> Bamini conversion."""
from src.core.tamil_converter import (
    bamini_to_unicode,
    find_unconverted_tamil_chars,
    normalize_tamil_unicode,
    unicode_to_bamini,
)


def test_vowels_and_aytham():
    pairs = [
        ("அ", "m"), ("ஆ", "M"), ("இ", ","), ("ஈ", "<"),
        ("உ", "c"), ("ஊ", "C"), ("எ", "v"), ("ஏ", "V"),
        ("ஐ", "I"), ("ஒ", "x"), ("ஓ", "X"), ("ஔ", "xs"), ("ஃ", "/"),
    ]
    for uni, expected_bam in pairs:
        bam = unicode_to_bamini(uni)
        assert bam == expected_bam, f"{uni}: expected {expected_bam!r}, got {bam!r}"
        assert bamini_to_unicode(bam) == uni


def test_special_bamini_glyphs():
    assert unicode_to_bamini("டி") == "b"
    assert unicode_to_bamini("டீ") == "B"
    assert unicode_to_bamini("கூ") == "$"
    assert unicode_to_bamini("சூ") == "#"
    assert unicode_to_bamini("டூ") == "^"
    assert unicode_to_bamini("மூ") == "%"
    assert unicode_to_bamini("ரூ") == "&"
    assert unicode_to_bamini("தூ") == "J}"
    assert unicode_to_bamini("பூ") == "G+"
    assert unicode_to_bamini("ஸ்ரீ") == "="
    assert unicode_to_bamini("க்ஷ") == "~"
    assert unicode_to_bamini("க்ஷ்") == "~;"


def test_prebase_kombu_reordering():
    assert unicode_to_bamini("கெ") == "nf"
    assert unicode_to_bamini("கே") == "Nf"
    assert unicode_to_bamini("கை") == "if"
    assert unicode_to_bamini("கொ") == "nfh"
    assert unicode_to_bamini("கோ") == "Nfh"
    assert unicode_to_bamini("கௌ") == "nfs"


def test_church_worship_lyrics_roundtrip_and_zero_unconverted():
    lyrics = (
        "ஆண்டவரே என் ஆயன்\n"
        "எனக்குக் குறைவு ஏதுமில்லை\n"
        "தூய ஆவியானவரே பூமியெங்கும்\n"
        "இயேசு கிறிஸ்து ஜெபம் கேட்பார்\n"
        "மூகமும் ரூபமும் கூடும் சூழலில்\n"
        "ஸ்ரீ க்ஷேமம் டிசம்பர் டீம்\n"
        "அல்லேலூயா ஆமென் 123"
    )
    bam = unicode_to_bamini(lyrics)
    assert find_unconverted_tamil_chars(bam) == []
    restored = bamini_to_unicode(bam)
    assert restored == normalize_tamil_unicode(lyrics)


def test_decomposed_unicode_sequences():
    decomposed = "க\u0BC6\u0BBE ஞ\u0BC7\u0BBE ஒ\u0BD7"
    bam = unicode_to_bamini(decomposed)
    assert find_unconverted_tamil_chars(bam) == []
    assert bam == "nfh NQh xs"
