"""Intelligent automatic and manual lyric-to-slide splitting engine."""
from __future__ import annotations

import re
from typing import List, Tuple

from .models import SlideItem

MANUAL_BREAK_MARKER = "[NEW SLIDE]"
_MANUAL_BREAK_RE = re.compile(r"\[NEW\s+SLIDE\]", re.IGNORECASE)
_SENTENCE_END_RE = re.compile(r"[.!?।;:,—\-–\u0964]$")


def strip_break_markers(text: str) -> str:
    """Guarantee [NEW SLIDE] markers never leak into exported slides."""
    cleaned = _MANUAL_BREAK_RE.sub("", text or "")
    lines = [ln.rstrip() for ln in cleaned.splitlines()]
    # Remove leading/trailing empty lines
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    return "\n".join(lines)


def _split_stanza_intelligently(
    lines: List[str], min_lines: int = 4, max_lines: int = 6
) -> List[List[str]]:
    """Divide a single contiguous stanza into balanced slides of min_lines..max_lines.

    Rules:
    - Never split a stanza if len(lines) <= max_lines.
    - Prefer split points at sentence/phrase endings (., !, ?, ,, ;, :).
    - Avoid creating orphan slides (1-2 lines at the end) by balancing chunk sizes.
    - Preserve exact original line order.
    """
    n = len(lines)
    if n == 0:
        return []
    if n <= max_lines:
        return [lines]

    min_l = max(1, min(min_lines, max_lines))
    max_l = max(min_l, max_lines)

    # Dynamic programming to choose optimal split points minimizing penalty
    # Penalty discourages:
    # 1. Sizes outside [min_l, max_l] (especially tiny orphans of 1-2 lines)
    # 2. Splitting mid-sentence (when the line has no punctuation ending)
    # 3. Unbalanced slide lengths across the stanza
    target = (min_l + max_l) / 2.0
    INF = 1e9
    dp = [INF] * (n + 1)
    prev = [-1] * (n + 1)
    dp[0] = 0.0

    for end in range(1, n + 1):
        # Consider chunk lengths from 1 up to max_l
        for length in range(1, min(max_l, end) + 1):
            start = end - length
            if dp[start] >= INF:
                continue

            cost = 0.0
            # Size penalty
            if length < min_l:
                # Strongly penalize tiny orphan chunks (1-2 lines), lighter if 3 lines
                cost += (min_l - length) * 18.0 + (25.0 if length <= 2 else 0.0)
            else:
                # Gentle preference toward balanced lengths near target
                cost += abs(length - target) * 1.5

            # Phrase/sentence continuity penalty (only for internal splits)
            if end < n:
                last_line = lines[end - 1].strip()
                if not _SENTENCE_END_RE.search(last_line):
                    cost += 3.5

            total = dp[start] + cost
            if total < dp[end]:
                dp[end] = total
                prev[end] = start

    # Reconstruct chunks in original order
    chunks: List[List[str]] = []
    idx = n
    while idx > 0:
        start = prev[idx]
        if start < 0:
            # Fallback safety
            start = max(0, idx - max_l)
        chunks.append(lines[start:idx])
        idx = start
    chunks.reverse()
    return chunks


def split_lyrics_to_slides(
    raw_lyrics: str,
    mode: str = "auto",
    min_lines: int = 4,
    max_lines: int = 6,
) -> List[SlideItem]:
    """Convert raw lyrics text into SlideItem objects.

    Mode A ("auto"):
      - Respects any explicit [NEW SLIDE] markers as hard breaks.
      - Within each section, splits stanzas (separated by blank lines) and
        intelligently divides long stanzas into ~4-6 lines per slide.
      - Never includes [NEW SLIDE] in the resulting slides.

    Mode B ("manual"):
      - Splits strictly on [NEW SLIDE] markers.
      - Never includes [NEW SLIDE] in the resulting slides.
    """
    if not raw_lyrics or not raw_lyrics.strip():
        return []

    # Normalize line endings
    normalized = raw_lyrics.replace("\r\n", "\n").replace("\r", "\n")

    # Split first by manual [NEW SLIDE] markers (honored in BOTH modes)
    manual_sections = _MANUAL_BREAK_RE.split(normalized)

    slides: List[SlideItem] = []

    if mode == "manual":
        for sec in manual_sections:
            cleaned = strip_break_markers(sec)
            if cleaned:
                slides.append(SlideItem(unicode_text=cleaned))
        return slides

    # Mode A: Automatic intelligent splitting
    for sec in manual_sections:
        sec_clean = sec.strip()
        if not sec_clean:
            continue

        # Split section into stanzas separated by one or more blank lines
        stanzas: List[List[str]] = []
        current: List[str] = []
        for line in sec_clean.splitlines():
            stripped = line.strip()
            if not stripped:
                if current:
                    stanzas.append(current)
                    current = []
            else:
                current.append(stripped)
        if current:
            stanzas.append(current)

        # Group very tiny adjacent stanzas only if combined <= max_lines and
        # the first stanza is just 1-2 lines (e.g., short refrain intro)
        for stanza in stanzas:
            for chunk in _split_stanza_intelligently(stanza, min_lines=min_lines, max_lines=max_lines):
                text = "\n".join(chunk)
                if text.strip():
                    slides.append(SlideItem(unicode_text=text))

    return slides


def merge_two_slides(first: SlideItem, second: SlideItem) -> SlideItem:
    """Combine two consecutive slides into one, preserving first slide's style."""
    combined_text = "\n".join(
        part for part in (first.unicode_text.strip(), second.unicode_text.strip()) if part
    )
    return SlideItem(
        unicode_text=combined_text,
        use_custom_style=first.use_custom_style,
        style_override=first.style_override.clone() if first.style_override else None,
    )


def split_single_slide(slide: SlideItem, split_after_line: int | None = None) -> Tuple[SlideItem, SlideItem]:
    """Split one slide into two slides at the given 1-based line index (or midpoint)."""
    lines = [ln for ln in slide.unicode_text.splitlines()]
    if len(lines) <= 1:
        return (
            slide.clone(),
            SlideItem(
                unicode_text="",
                use_custom_style=slide.use_custom_style,
                style_override=slide.style_override.clone() if slide.style_override else None,
            ),
        )

    if split_after_line is None or split_after_line <= 0 or split_after_line >= len(lines):
        split_after_line = len(lines) // 2

    part1 = "\n".join(lines[:split_after_line]).strip()
    part2 = "\n".join(lines[split_after_line:]).strip()
    s1 = SlideItem(
        unicode_text=part1,
        use_custom_style=slide.use_custom_style,
        style_override=slide.style_override.clone() if slide.style_override else None,
    )
    s2 = SlideItem(
        unicode_text=part2,
        use_custom_style=slide.use_custom_style,
        style_override=slide.style_override.clone() if slide.style_override else None,
    )
    return s1, s2
