"""Import existing PowerPoint (.pptx) presentations into editable Tamil Lyrics PPT Maker projects."""
from __future__ import annotations

from pathlib import Path
from typing import List, Optional

from pptx import Presentation
from pptx.enum.dml import MSO_FILL
from pptx.enum.text import PP_ALIGN

from .models import ProjectData, SlideDimensions, SlideItem, SlideStyle
from .splitter import MANUAL_BREAK_MARKER


def _rgb_to_hex(rgb_obj) -> Optional[str]:
    if rgb_obj is None:
        return None
    try:
        return f"#{str(rgb_obj).upper()}"
    except Exception:
        return None


def _extract_slide_style(slide, base_style: SlideStyle) -> SlideStyle:
    style = base_style.clone()

    # Extract solid background color if set
    try:
        fill = slide.background.fill
        if fill.type == MSO_FILL.SOLID and fill.fore_color and fill.fore_color.rgb:
            bg_hex = _rgb_to_hex(fill.fore_color.rgb)
            if bg_hex:
                style.background_mode = "solid"
                style.background_color = bg_hex
    except Exception:
        pass

    # Extract text formatting from first text-bearing shape/paragraph/run
    for shape in slide.shapes:
        if not shape.has_text_frame:
            continue
        tf = shape.text_frame
        for p in tf.paragraphs:
            if p.alignment == PP_ALIGN.LEFT:
                style.alignment = "left"
            elif p.alignment == PP_ALIGN.RIGHT:
                style.alignment = "right"
            elif p.alignment == PP_ALIGN.CENTER:
                style.alignment = "center"

            for run in p.runs:
                if run.text and run.text.strip():
                    if run.font.name:
                        style.font_family = run.font.name
                        if "bamini" in run.font.name.lower():
                            style.encoding = "bamini"
                    if run.font.size is not None:
                        style.font_size = max(14, min(140, int(round(run.font.size.pt))))
                    if run.font.bold is not None:
                        style.bold = bool(run.font.bold)
                    try:
                        if run.font.color and run.font.color.rgb:
                            fg_hex = _rgb_to_hex(run.font.color.rgb)
                            if fg_hex:
                                style.text_color = fg_hex
                    except Exception:
                        pass
                    return style
    return style


def import_pptx_to_project(
    pptx_path: str | Path,
    default_font: str = "Noto Sans Tamil",
) -> ProjectData:
    """Load an existing .pptx file into an editable ProjectData object."""
    src = Path(pptx_path)
    prs = Presentation(str(src))

    w_in = round(float(prs.slide_width.inches), 3) if prs.slide_width else 13.333
    h_in = round(float(prs.slide_height.inches), 3) if prs.slide_height else 7.5

    if abs(w_in - 13.333) < 0.1 and abs(h_in - 7.5) < 0.1:
        dims = SlideDimensions.widescreen_16_9()
    elif abs(w_in - 10.0) < 0.1 and abs(h_in - 7.5) < 0.1:
        dims = SlideDimensions.standard_4_3()
    else:
        dims = SlideDimensions(preset="custom", width_in=w_in, height_in=h_in)

    base_style = SlideStyle(font_family=default_font)
    slides: List[SlideItem] = []

    for idx, slide in enumerate(prs.slides):
        text_parts: List[str] = []
        for shape in slide.shapes:
            if not shape.has_text_frame:
                continue
            lines = [p.text for p in shape.text_frame.paragraphs]
            block = "\n".join(lines).strip("\n")
            if block.strip():
                text_parts.append(block)

        slide_text = "\n".join(text_parts)
        extracted_style = _extract_slide_style(slide, base_style)

        if idx == 0:
            base_style = extracted_style.clone()
            slides.append(SlideItem(unicode_text=slide_text))
        else:
            is_different = extracted_style.to_dict() != base_style.to_dict()
            slides.append(
                SlideItem(
                    unicode_text=slide_text,
                    use_custom_style=is_different,
                    style_override=extracted_style if is_different else None,
                )
            )

    raw_lyrics = f"\n{MANUAL_BREAK_MARKER}\n".join(s.unicode_text for s in slides)

    return ProjectData(
        name=src.stem or "Imported Presentation",
        raw_lyrics=raw_lyrics,
        split_mode="manual",
        dimensions=dims,
        default_style=base_style,
        slides=slides,
    )
