"""Strict lyric-only editable PowerPoint (.pptx) exporter using python-pptx.

Guarantees:
- Blank slide layout with ZERO titles, slide numbers, headers, footers, logos, or watermarks.
- Every slide contains ONLY one editable native PowerPoint text box with the song lyrics.
- Sets both Latin (<a:latin>) and Complex Script (<a:cs>) font typefaces so Tamil Unicode
  renders accurately in Microsoft PowerPoint and LibreOffice Impress.
- Supports Unicode Tamil export and Bamini-encoded export.
- Supports solid and gradient backgrounds, custom slide dimensions, alignment,
  line spacing, letter spacing, margins, position offsets, and smart auto-fit.
"""
from __future__ import annotations

import math
import shutil
from datetime import datetime
from pathlib import Path
from typing import Optional, Tuple

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml import parse_xml
from pptx.util import Inches, Pt

from .models import ProjectData, SlideItem, SlideStyle
from .splitter import strip_break_markers
from .tamil_converter import unicode_to_bamini


def _hex_to_rgb(hex_color: str, fallback: Tuple[int, int, int] = (0, 0, 0)) -> RGBColor:
    s = (hex_color or "").strip().lstrip("#")
    if len(s) == 3:
        s = "".join(c * 2 for c in s)
    if len(s) != 6:
        return RGBColor(*fallback)
    try:
        return RGBColor(int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))
    except ValueError:
        return RGBColor(*fallback)


def _apply_background(slide, style: SlideStyle) -> None:
    bg = slide.background
    fill = bg.fill
    if style.background_mode == "gradient":
        fill.gradient()
        fill.gradient_angle = float(style.gradient_angle % 360)
        stops = fill.gradient_stops
        stops[0].position = 0.0
        stops[0].color.rgb = _hex_to_rgb(style.background_color, (0, 0, 0))
        stops[1].position = 1.0
        stops[1].color.rgb = _hex_to_rgb(style.gradient_end_color, (30, 58, 138))
    else:
        fill.solid()
        fill.fore_color.rgb = _hex_to_rgb(style.background_color, (0, 0, 0))


def _set_complex_script_font(run, font_family: str, letter_spacing_pt: float = 0.0) -> None:
    """Set <a:cs> and <a:ea> font tags plus optional letter spacing on a run's rPr XML."""
    rPr = run._r.get_or_add_rPr()
    # Set letter spacing in hundredths of a point (OpenXML spc attribute)
    if abs(letter_spacing_pt) > 0.01:
        rPr.set("spc", str(int(round(letter_spacing_pt * 100))))

    # Remove existing cs/ea nodes if present to avoid duplicates
    for tag in ("a:cs", "a:ea"):
        existing = rPr.find(qn(tag))
        if existing is not None:
            rPr.remove(existing)

    # Escape XML quotes in font family name
    safe_font = (
        font_family.replace("&", "&amp;")
        .replace('"', "&quot;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )
    cs_el = parse_xml(f'<a:cs xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" typeface="{safe_font}"/>')
    rPr.append(cs_el)


def _count_wrapped_lines(line: str, max_chars: int) -> int:
    words = line.split()
    if not words:
        return 1
    lines_used = 1
    cur_len = 0
    for w in words:
        wlen = len(w)
        if wlen > max_chars:
            # Long single word wraps across lines
            if cur_len > 0:
                lines_used += 1
                cur_len = 0
            extra = math.ceil(wlen / max_chars)
            lines_used += max(0, extra - 1)
            cur_len = wlen % max_chars or max_chars
        elif cur_len == 0:
            cur_len = wlen
        elif cur_len + 1 + wlen <= max_chars:
            cur_len += 1 + wlen
        else:
            lines_used += 1
            cur_len = wlen
    return lines_used


def compute_autofit_font_size(
    text: str,
    box_width_in: float,
    box_height_in: float,
    requested_pt: int = 96,
    line_spacing: float = 1.25,
    bold: bool = True,
    min_pt: int = 18,
    max_pt: int = 96,
    maximize: bool = True,
) -> int:
    """Compute the largest crisp font size that fits all lyrics cleanly inside the slide.

    When maximize=True, scales UP or DOWN between min_pt and max_pt so 2-3 line slides
    fill the screen boldly while 5-6 line slides fit without overflowing.
    """
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()] or [""]
    box_w_pt = max(72.0, box_width_in * 72.0 * 0.92)
    box_h_pt = max(72.0, box_height_in * 72.0 * 0.90)

    # Tamil & Bamini glyphs average ~0.66-0.72 em width
    char_width_factor = 0.71 if bold else 0.64
    upper_bound = max(min_pt, max_pt if maximize else requested_pt)

    # Binary search for the maximum font size that fits both width and height
    lo, hi = min_pt, upper_bound
    best = min_pt
    while lo <= hi:
        mid = (lo + hi) // 2
        chars_per_line = max(4, int(box_w_pt / (mid * char_width_factor)))
        total_visual_lines = sum(_count_wrapped_lines(ln, chars_per_line) for ln in lines)
        total_height_pt = total_visual_lines * mid * max(1.0, line_spacing)
        if total_height_pt <= box_h_pt:
            best = mid
            lo = mid + 1
        else:
            hi = mid - 1

    return max(min_pt, best)


def export_project_to_pptx(
    project: ProjectData,
    output_path: str | Path,
    encoding_override: Optional[str] = None,
    backup_dir: Optional[str | Path] = None,
) -> Tuple[Path, Optional[Path]]:
    """Export project slides to a standard editable .pptx file.

    Returns (exported_path, backup_path_or_None).
    """
    out = Path(output_path)
    if out.suffix.lower() != ".pptx":
        out = out.with_suffix(".pptx")
    out.parent.mkdir(parents=True, exist_ok=True)

    prs = Presentation()
    prs.slide_width = Inches(max(4.0, float(project.dimensions.width_in)))
    prs.slide_height = Inches(max(3.0, float(project.dimensions.height_in)))

    # Layout index 6 is the standard Blank slide layout (zero placeholders)
    blank_layout = prs.slide_layouts[6]

    align_map = {
        "left": PP_ALIGN.LEFT,
        "center": PP_ALIGN.CENTER,
        "right": PP_ALIGN.RIGHT,
    }
    valign_map = {
        "top": MSO_ANCHOR.TOP,
        "middle": MSO_ANCHOR.MIDDLE,
        "bottom": MSO_ANCHOR.BOTTOM,
    }

    for slide_item in project.slides:
        style = slide_item.effective_style(project.default_style)
        slide = prs.slides.add_slide(blank_layout)
        _apply_background(slide, style)

        # Clean lyrics strictly (never allow [NEW SLIDE] markers)
        clean_unicode = strip_break_markers(slide_item.unicode_text)
        active_encoding = encoding_override or style.encoding
        if active_encoding == "bamini":
            display_text = unicode_to_bamini(clean_unicode)
            export_font = style.font_family if "bamini" in style.font_family.lower() else "Bamini"
        else:
            display_text = clean_unicode
            export_font = style.font_family

        # Compute text box bounds with margins and user offsets, clamped inside slide
        slide_w = float(project.dimensions.width_in)
        slide_h = float(project.dimensions.height_in)
        left_in = max(0.1, min(slide_w - 1.5, style.margin_left + style.offset_x))
        top_in = max(0.1, min(slide_h - 1.0, style.margin_top + style.offset_y))
        width_in = max(1.0, slide_w - style.margin_left - style.margin_right)
        height_in = max(1.0, slide_h - style.margin_top - style.margin_bottom)

        if left_in + width_in > slide_w - 0.05:
            width_in = max(1.0, slide_w - left_in - 0.05)
        if top_in + height_in > slide_h - 0.05:
            height_in = max(1.0, slide_h - top_in - 0.05)

        textbox = slide.shapes.add_textbox(
            Inches(left_in), Inches(top_in), Inches(width_in), Inches(height_in)
        )
        tf = textbox.text_frame
        tf.word_wrap = True
        tf.vertical_anchor = valign_map.get(style.vertical_alignment, MSO_ANCHOR.MIDDLE)
        tf.margin_left = Inches(0.05)
        tf.margin_right = Inches(0.05)
        tf.margin_top = Inches(0.05)
        tf.margin_bottom = Inches(0.05)

        if style.auto_fit:
            tf.auto_size = MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE
            effective_pt = compute_autofit_font_size(
                display_text,
                box_width_in=width_in,
                box_height_in=height_in,
                requested_pt=style.font_size,
                line_spacing=style.line_spacing,
                bold=style.bold,
                max_pt=getattr(style, "max_auto_font_size", 96),
                maximize=True,
            )
        else:
            tf.auto_size = MSO_AUTO_SIZE.NONE
            effective_pt = style.font_size

        text_rgb = _hex_to_rgb(style.text_color, (255, 255, 255))
        lines = display_text.splitlines() if display_text else [""]

        for idx, line_text in enumerate(lines):
            p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
            p.alignment = align_map.get(style.alignment, PP_ALIGN.CENTER)
            p.line_spacing = max(0.8, float(style.line_spacing))
            p.space_before = Pt(0)
            p.space_after = Pt(0)

            run = p.add_run()
            run.text = line_text
            run.font.name = export_font
            run.font.size = Pt(effective_pt)
            run.font.bold = bool(style.bold)
            run.font.color.rgb = text_rgb
            _set_complex_script_font(run, export_font, style.letter_spacing)

    prs.save(str(out))

    backup_path: Optional[Path] = None
    if backup_dir is not None:
        bdir = Path(backup_dir)
        bdir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = bdir / f"{out.stem}_backup_{stamp}.pptx"
        shutil.copy2(out, backup_path)

    return out, backup_path
