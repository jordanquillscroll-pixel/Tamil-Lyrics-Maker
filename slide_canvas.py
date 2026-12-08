"""Accurate live slide preview canvas matching PowerPoint dimensions and formatting."""
from __future__ import annotations

import math
from typing import Optional

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontMetricsF,
    QLinearGradient,
    QPainter,
    QPen,
    QTextBlockFormat,
    QTextCharFormat,
    QTextCursor,
    QTextDocument,
    QTextOption,
)
from PySide6.QtWidgets import QSizePolicy, QWidget

from ..core.models import SlideDimensions, SlideItem, SlideStyle
from ..core.pptx_exporter import compute_autofit_font_size
from ..core.splitter import strip_break_markers
from ..core.tamil_converter import unicode_to_bamini


class SlideCanvas(QWidget):
    """Renders a single lyric-only slide accurately at any widget size."""

    def __init__(self, parent: Optional[QWidget] = None, draw_border: bool = True) -> None:
        super().__init__(parent)
        self._slide: Optional[SlideItem] = None
        self._style: SlideStyle = SlideStyle()
        self._dimensions: SlideDimensions = SlideDimensions.widescreen_16_9()
        self._screen_mode: str = "normal"  # "normal" | "black" | "white"
        self._draw_border = draw_border
        self._opacity: float = 1.0
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumSize(240, 150)

    def set_slide_data(
        self,
        slide: Optional[SlideItem],
        default_style: SlideStyle,
        dimensions: SlideDimensions,
        screen_mode: str = "normal",
    ) -> None:
        self._slide = slide
        self._style = slide.effective_style(default_style) if slide else default_style
        self._dimensions = dimensions
        self._screen_mode = screen_mode
        self.update()

    def set_screen_mode(self, mode: str) -> None:
        self._screen_mode = mode
        self.update()

    def set_content_opacity(self, value: float) -> None:
        self._opacity = max(0.0, min(1.0, value))
        self.update()

    def _compute_slide_rect(self) -> QRectF:
        w = max(1.0, float(self.width()))
        h = max(1.0, float(self.height()))
        pad = 12.0 if self._draw_border else 0.0
        avail_w = max(10.0, w - 2 * pad)
        avail_h = max(10.0, h - 2 * pad)
        aspect = max(0.2, float(self._dimensions.width_in) / max(0.2, float(self._dimensions.height_in)))

        if avail_w / avail_h > aspect:
            sh = avail_h
            sw = sh * aspect
        else:
            sw = avail_w
            sh = sw / aspect

        x = (w - sw) / 2.0
        y = (h - sh) / 2.0
        return QRectF(x, y, sw, sh)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

        slide_rect = self._compute_slide_rect()

        # Subtle drop frame outside slide in designer mode
        if self._draw_border:
            painter.fillRect(self.rect(), QColor("#E2E8F0") if self.palette().window().color().lightness() > 128 else QColor("#020617"))
        else:
            painter.fillRect(self.rect(), QColor("#000000"))

        # Screen blanking overrides (for Presentation Mode / Phone Remote)
        if self._screen_mode == "black":
            painter.fillRect(slide_rect, QColor("#000000"))
            return
        if self._screen_mode == "white":
            painter.fillRect(slide_rect, QColor("#FFFFFF"))
            return

        # 1. Background fill (Solid or Gradient)
        style = self._style
        if style.background_mode == "gradient":
            angle_rad = math.radians(style.gradient_angle % 360)
            cx, cy = slide_rect.center().x(), slide_rect.center().y()
            dx = math.cos(angle_rad) * slide_rect.width() * 0.5
            dy = math.sin(angle_rad) * slide_rect.height() * 0.5
            grad = QLinearGradient(QPointF(cx - dx, cy - dy), QPointF(cx + dx, cy + dy))
            grad.setColorAt(0.0, QColor(style.background_color))
            grad.setColorAt(1.0, QColor(style.gradient_end_color))
            painter.fillRect(slide_rect, grad)
        else:
            painter.fillRect(slide_rect, QColor(style.background_color))

        # 2. Strict Lyric-Only Text Box
        if self._slide is not None:
            clean_text = strip_break_markers(self._slide.unicode_text)
            if style.encoding == "bamini":
                display_text = unicode_to_bamini(clean_text)
                font_name = style.font_family if "bamini" in style.font_family.lower() else "Bamini"
            else:
                display_text = clean_text
                font_name = style.font_family

            slide_w_in = max(1.0, float(self._dimensions.width_in))
            slide_h_in = max(1.0, float(self._dimensions.height_in))
            px_per_in_x = slide_rect.width() / slide_w_in
            px_per_in_y = slide_rect.height() / slide_h_in

            left_in = max(0.1, min(slide_w_in - 1.5, style.margin_left + style.offset_x))
            top_in = max(0.1, min(slide_h_in - 1.0, style.margin_top + style.offset_y))
            width_in = max(1.0, slide_w_in - style.margin_left - style.margin_right)
            height_in = max(1.0, slide_h_in - style.margin_top - style.margin_bottom)

            if left_in + width_in > slide_w_in - 0.05:
                width_in = max(1.0, slide_w_in - left_in - 0.05)
            if top_in + height_in > slide_h_in - 0.05:
                height_in = max(1.0, slide_h_in - top_in - 0.05)

            box_rect = QRectF(
                slide_rect.left() + left_in * px_per_in_x,
                slide_rect.top() + top_in * px_per_in_y,
                width_in * px_per_in_x,
                height_in * px_per_in_y,
            )

            if style.auto_fit:
                pt_size = compute_autofit_font_size(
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
                pt_size = style.font_size

            # Convert PowerPoint points (1/72 inch) to widget pixels accurately
            pixel_font_size = max(6.0, (pt_size / 72.0) * px_per_in_y)

            font = QFont(font_name)
            font.setPixelSize(int(round(pixel_font_size)))
            font.setBold(bool(style.bold))
            if abs(style.letter_spacing) > 0.01:
                font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, (style.letter_spacing / 72.0) * px_per_in_x)

            doc = QTextDocument()
            doc.setDocumentMargin(0)
            doc.setDefaultFont(font)
            doc.setTextWidth(box_rect.width())

            opt = QTextOption()
            opt.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
            align_flag = {
                "left": Qt.AlignmentFlag.AlignLeft,
                "center": Qt.AlignmentFlag.AlignHCenter,
                "right": Qt.AlignmentFlag.AlignRight,
            }.get(style.alignment, Qt.AlignmentFlag.AlignHCenter)
            opt.setAlignment(align_flag)
            doc.setDefaultTextOption(opt)

            cursor = QTextCursor(doc)
            block_fmt = QTextBlockFormat()
            block_fmt.setAlignment(align_flag)
            block_fmt.setLineHeight(
                max(80.0, float(style.line_spacing) * 100.0),
                QTextBlockFormat.LineHeightTypes.ProportionalHeight.value,
            )
            char_fmt = QTextCharFormat()
            char_fmt.setFont(font)
            char_fmt.setForeground(QColor(style.text_color))

            lines = display_text.splitlines() if display_text else [""]
            for i, line in enumerate(lines):
                if i > 0:
                    cursor.insertBlock(block_fmt, char_fmt)
                else:
                    cursor.setBlockFormat(block_fmt)
                cursor.insertText(line, char_fmt)

            # Vertical alignment inside box_rect
            doc_height = doc.size().height()
            if style.vertical_alignment == "top":
                draw_y = box_rect.top()
            elif style.vertical_alignment == "bottom":
                draw_y = box_rect.bottom() - doc_height
            else:
                draw_y = box_rect.top() + (box_rect.height() - doc_height) / 2.0

            painter.save()
            painter.setOpacity(self._opacity)
            painter.setClipRect(slide_rect)
            painter.translate(box_rect.left(), draw_y)
            doc.drawContents(painter)
            painter.restore()

        if self._draw_border:
            pen = QPen(QColor("#94A3B8"), 1.0)
            painter.setPen(pen)
            painter.drawRect(slide_rect)
