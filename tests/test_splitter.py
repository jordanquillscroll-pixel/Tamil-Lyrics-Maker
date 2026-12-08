"""Tests for automatic and manual lyric-to-slide splitting."""
from src.core.splitter import (
    MANUAL_BREAK_MARKER,
    merge_two_slides,
    split_lyrics_to_slides,
    split_single_slide,
)


def test_auto_split_balanced_4_to_6_lines():
    lines = [f"பாடல் வரி எண் {i}." for i in range(1, 11)]  # 10 lines -> should split 5+5 or 4+6, never 6+4 or 6+3+1
    slides = split_lyrics_to_slides("\n".join(lines), mode="auto", min_lines=4, max_lines=6)
    assert len(slides) == 2
    counts = [len(s.unicode_text.splitlines()) for s in slides]
    assert all(4 <= c <= 6 for c in counts)
    # Original order preserved
    combined = "\n".join(s.unicode_text for s in slides)
    assert combined == "\n".join(lines)


def test_manual_break_never_leaks_into_slides():
    raw = (
        "வரி 1\nவரி 2\nவரி 3\nவரி 4\n"
        f"{MANUAL_BREAK_MARKER}\n"
        "வரி 5\nவரி 6\nவரி 7\nவரி 8"
    )
    for mode in ("auto", "manual"):
        slides = split_lyrics_to_slides(raw, mode=mode)
        assert len(slides) == 2
        for s in slides:
            assert MANUAL_BREAK_MARKER not in s.unicode_text
            assert "NEW SLIDE" not in s.unicode_text.upper()


def test_merge_and_split_slides():
    raw = "வரி 1\nவரி 2\n\nவரி 3\nவரி 4"
    slides = split_lyrics_to_slides(raw, mode="auto")
    assert len(slides) == 2
    merged = merge_two_slides(slides[0], slides[1])
    assert len(merged.unicode_text.splitlines()) == 4

    s1, s2 = split_single_slide(merged, split_after_line=2)
    assert s1.unicode_text == "வரி 1\nவரி 2"
    assert s2.unicode_text == "வரி 3\nவரி 4"
