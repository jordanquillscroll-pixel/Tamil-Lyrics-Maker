"""Right-side Slide Design Customization panel with live updates and Church presets."""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ..core.font_manager import FontManager
from ..core.models import SlideDimensions, SlideStyle


class DesignPanel(QScrollArea):
    """Comprehensive slide design panel updating the live preview immediately."""

    style_changed = Signal(SlideStyle, bool)  # (new_style, is_slide_override)
    apply_to_all_requested = Signal(SlideStyle)
    dimensions_changed = Signal(SlideDimensions)
    font_imported = Signal(str)

    def __init__(self, font_manager: FontManager, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.font_manager = font_manager
        self._blocking = False
        self._style = SlideStyle()
        self._dimensions = SlideDimensions.widescreen_16_9()

        self.setWidgetResizable(True)
        self.setMinimumWidth(305)
        self.setMaximumWidth(375)
        self.setFrameShape(QScrollArea.Shape.NoFrame)

        container = QWidget()
        self.setWidget(container)
        root = QVBoxLayout(container)
        root.setContentsMargins(10, 8, 10, 16)
        root.setSpacing(10)

        # --- Per-Slide vs Global Scope ---
        scope_box = QGroupBox("Per-Slide / Global Formatting")
        scope_lay = QVBoxLayout(scope_box)
        self.chk_custom_slide = QCheckBox("Customize selected slide only")
        self.chk_custom_slide.toggled.connect(self._emit_style)
        self.btn_apply_all = QPushButton("Apply This Formatting to All Slides")
        self.btn_apply_all.clicked.connect(lambda: self.apply_to_all_requested.emit(self._collect_style()))
        scope_lay.addWidget(self.chk_custom_slide)
        scope_lay.addWidget(self.btn_apply_all)
        root.addWidget(scope_box)

        # --- Quick Church Presets & Background ---
        bg_box = QGroupBox("Background & Quick Themes")
        bg_lay = QVBoxLayout(bg_box)

        preset_row1 = QHBoxLayout()
        btn_black = QPushButton("Pure Black")
        btn_black.clicked.connect(lambda: self._apply_bg_preset("#000000", "#FFFFFF", "solid"))
        btn_white = QPushButton("Pure White")
        btn_white.clicked.connect(lambda: self._apply_bg_preset("#FFFFFF", "#000000", "solid"))
        preset_row1.addWidget(btn_black)
        preset_row1.addWidget(btn_white)
        bg_lay.addLayout(preset_row1)

        preset_row2 = QHBoxLayout()
        btn_navy = QPushButton("Navy & Gold")
        btn_navy.clicked.connect(lambda: self._apply_bg_preset("#0B1B3B", "#FDE68A", "gradient", "#1E3A8A"))
        btn_royal = QPushButton("Royal Purple")
        btn_royal.clicked.connect(lambda: self._apply_bg_preset("#2E1065", "#FFFFFF", "gradient", "#581C87"))
        preset_row2.addWidget(btn_navy)
        preset_row2.addWidget(btn_royal)
        bg_lay.addLayout(preset_row2)

        bg_form = QFormLayout()
        self.cmb_bg_mode = QComboBox()
        self.cmb_bg_mode.addItems(["Solid Colour", "Gradient"])
        self.cmb_bg_mode.currentIndexChanged.connect(self._on_bg_mode_changed)
        bg_form.addRow("Style:", self.cmb_bg_mode)

        self.btn_bg_color = QPushButton("#000000")
        self.btn_bg_color.clicked.connect(self._pick_bg_color)
        bg_form.addRow("Primary Colour:", self.btn_bg_color)

        self.btn_grad_end = QPushButton("#1E3A8A")
        self.btn_grad_end.clicked.connect(self._pick_grad_end)
        bg_form.addRow("Gradient End:", self.btn_grad_end)

        self.spn_grad_angle = QSpinBox()
        self.spn_grad_angle.setRange(0, 359)
        self.spn_grad_angle.setValue(135)
        self.spn_grad_angle.setSuffix("°")
        self.spn_grad_angle.valueChanged.connect(self._emit_style)
        bg_form.addRow("Gradient Angle:", self.spn_grad_angle)
        bg_lay.addLayout(bg_form)
        root.addWidget(bg_box)

        # --- Tamil Font & Auto-Maximize ---
        txt_box = QGroupBox("Tamil Font & Auto-Size")
        txt_lay = QVBoxLayout(txt_box)
        txt_form = QFormLayout()

        self.cmb_encoding = QComboBox()
        self.cmb_encoding.addItems(["Bamini Font (Auto-Convert)", "Unicode Tamil"])
        self.cmb_encoding.currentIndexChanged.connect(self._on_encoding_changed)
        txt_form.addRow("Output Format:", self.cmb_encoding)

        font_row = QHBoxLayout()
        self.cmb_font = QComboBox()
        self.cmb_font.setMaxVisibleItems(18)
        self.cmb_font.currentTextChanged.connect(self._on_font_changed)
        btn_import_font = QPushButton("+ Font")
        btn_import_font.setToolTip("Import custom .TTF or .OTF Tamil font (e.g. Bamini.ttf)")
        btn_import_font.setFixedWidth(68)
        btn_import_font.clicked.connect(self._import_font)
        font_row.addWidget(self.cmb_font, 1)
        font_row.addWidget(btn_import_font)
        txt_form.addRow("Font Family:", font_row)

        self.lbl_font_preview = QLabel("jkpo; ghly; (Bamini)")
        self.lbl_font_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_font_preview.setMinimumHeight(34)
        self.lbl_font_preview.setStyleSheet("border: 1px solid #94A3B8; border-radius: 6px; padding: 4px;")
        txt_form.addRow("Preview:", self.lbl_font_preview)

        self.btn_text_color = QPushButton("#FFFFFF")
        self.btn_text_color.clicked.connect(self._pick_text_color)
        txt_form.addRow("Text Colour:", self.btn_text_color)

        self.chk_autofit = QCheckBox("Auto-Maximize font to fill slide")
        self.chk_autofit.setChecked(True)
        self.chk_autofit.setToolTip("Automatically picks the largest clear font size for each slide's line count")
        self.chk_autofit.toggled.connect(self._on_autofit_toggled)
        txt_form.addRow(self.chk_autofit)

        self.spn_max_auto = QSpinBox()
        self.spn_max_auto.setRange(36, 140)
        self.spn_max_auto.setValue(96)
        self.spn_max_auto.setSuffix(" pt")
        self.spn_max_auto.valueChanged.connect(self._emit_style)
        txt_form.addRow("Max Auto Size:", self.spn_max_auto)

        size_row = QHBoxLayout()
        self.spn_font_size = QSpinBox()
        self.spn_font_size.setRange(14, 140)
        self.spn_font_size.setValue(54)
        self.spn_font_size.setSuffix(" pt")
        self.spn_font_size.valueChanged.connect(self._emit_style)
        self.chk_bold = QCheckBox("Bold")
        self.chk_bold.setChecked(True)
        self.chk_bold.toggled.connect(self._emit_style)
        size_row.addWidget(self.spn_font_size, 1)
        size_row.addWidget(self.chk_bold)
        txt_form.addRow("Manual Size:", size_row)

        self.cmb_align = QComboBox()
        self.cmb_align.addItems(["Center", "Left", "Right"])
        self.cmb_align.currentIndexChanged.connect(self._emit_style)
        txt_form.addRow("Horizontal Align:", self.cmb_align)

        self.cmb_valign = QComboBox()
        self.cmb_valign.addItems(["Middle", "Top", "Bottom"])
        self.cmb_valign.currentIndexChanged.connect(self._emit_style)
        txt_form.addRow("Vertical Align:", self.cmb_valign)

        self.spn_line_spacing = QDoubleSpinBox()
        self.spn_line_spacing.setRange(0.9, 3.0)
        self.spn_line_spacing.setSingleStep(0.05)
        self.spn_line_spacing.setValue(1.25)
        self.spn_line_spacing.valueChanged.connect(self._emit_style)
        txt_form.addRow("Line Spacing:", self.spn_line_spacing)

        self.spn_letter_spacing = QDoubleSpinBox()
        self.spn_letter_spacing.setRange(-2.0, 12.0)
        self.spn_letter_spacing.setSingleStep(0.5)
        self.spn_letter_spacing.setValue(0.0)
        self.spn_letter_spacing.setSuffix(" pt")
        self.spn_letter_spacing.valueChanged.connect(self._emit_style)
        txt_form.addRow("Letter Spacing:", self.spn_letter_spacing)

        txt_lay.addLayout(txt_form)
        root.addWidget(txt_box)

        # --- Position & Margins ---
        pos_box = QGroupBox("Margins & Position")
        pos_form = QFormLayout(pos_box)

        self.spn_margin_h = QDoubleSpinBox()
        self.spn_margin_h.setRange(0.1, 3.5)
        self.spn_margin_h.setSingleStep(0.1)
        self.spn_margin_h.setValue(0.55)
        self.spn_margin_h.setSuffix(" in")
        self.spn_margin_h.valueChanged.connect(self._emit_style)
        pos_form.addRow("Left/Right Margin:", self.spn_margin_h)

        self.spn_margin_v = QDoubleSpinBox()
        self.spn_margin_v.setRange(0.1, 2.5)
        self.spn_margin_v.setSingleStep(0.1)
        self.spn_margin_v.setValue(0.45)
        self.spn_margin_v.setSuffix(" in")
        self.spn_margin_v.valueChanged.connect(self._emit_style)
        pos_form.addRow("Top/Bottom Margin:", self.spn_margin_v)

        self.spn_offset_x = QDoubleSpinBox()
        self.spn_offset_x.setRange(-3.0, 3.0)
        self.spn_offset_x.setSingleStep(0.1)
        self.spn_offset_x.setValue(0.0)
        self.spn_offset_x.setSuffix(" in")
        self.spn_offset_x.valueChanged.connect(self._emit_style)
        pos_form.addRow("Horizontal Offset:", self.spn_offset_x)

        self.spn_offset_y = QDoubleSpinBox()
        self.spn_offset_y.setRange(-2.5, 2.5)
        self.spn_offset_y.setSingleStep(0.1)
        self.spn_offset_y.setValue(0.0)
        self.spn_offset_y.setSuffix(" in")
        self.spn_offset_y.valueChanged.connect(self._emit_style)
        pos_form.addRow("Vertical Offset:", self.spn_offset_y)

        root.addWidget(pos_box)

        # --- Slide Dimensions ---
        dim_box = QGroupBox("Slide Dimensions")
        dim_form = QFormLayout(dim_box)

        self.cmb_dim_preset = QComboBox()
        self.cmb_dim_preset.addItems(["16:9 Widescreen (Default)", "4:3 Standard", "Custom Dimensions"])
        self.cmb_dim_preset.currentIndexChanged.connect(self._on_dim_preset_changed)
        dim_form.addRow("Aspect Ratio:", self.cmb_dim_preset)

        self.spn_slide_w = QDoubleSpinBox()
        self.spn_slide_w.setRange(4.0, 30.0)
        self.spn_slide_w.setDecimals(3)
        self.spn_slide_w.setValue(13.333)
        self.spn_slide_w.setSuffix(" in")
        self.spn_slide_w.valueChanged.connect(self._on_custom_dim_changed)
        dim_form.addRow("Width:", self.spn_slide_w)

        self.spn_slide_h = QDoubleSpinBox()
        self.spn_slide_h.setRange(3.0, 20.0)
        self.spn_slide_h.setDecimals(3)
        self.spn_slide_h.setValue(7.500)
        self.spn_slide_h.setSuffix(" in")
        self.spn_slide_h.valueChanged.connect(self._on_custom_dim_changed)
        dim_form.addRow("Height:", self.spn_slide_h)

        root.addWidget(dim_box)
        root.addStretch(1)

        self.refresh_font_list()
        self._update_gradient_controls()
        self._update_autofit_controls()

    def refresh_font_list(self, select_family: Optional[str] = None) -> None:
        current = select_family or self.cmb_font.currentText()
        self._blocking = True
        self.cmb_font.clear()
        tamil, bamini_custom, other = self.font_manager.get_categorized_fonts()
        seen = set()
        for fam in bamini_custom + tamil + other:
            if fam not in seen:
                self.cmb_font.addItem(fam)
                seen.add(fam)
        if current:
            idx = self.cmb_font.findText(current)
            if idx >= 0:
                self.cmb_font.setCurrentIndex(idx)
        self._blocking = False
        self._update_font_preview()

    def load_from_state(self, style: SlideStyle, is_override: bool, dimensions: SlideDimensions) -> None:
        self._blocking = True
        self._style = style.clone()
        self._dimensions = SlideDimensions(**dimensions.to_dict())

        self.chk_custom_slide.setChecked(is_override)
        self.cmb_bg_mode.setCurrentIndex(1 if style.background_mode == "gradient" else 0)
        self._set_color_button(self.btn_bg_color, style.background_color)
        self._set_color_button(self.btn_grad_end, style.gradient_end_color)
        self.spn_grad_angle.setValue(int(style.gradient_angle))

        self.cmb_encoding.setCurrentIndex(0 if style.encoding == "bamini" else 1)
        idx = self.cmb_font.findText(style.font_family)
        if idx >= 0:
            self.cmb_font.setCurrentIndex(idx)
        else:
            self.cmb_font.addItem(style.font_family)
            self.cmb_font.setCurrentText(style.font_family)

        self._set_color_button(self.btn_text_color, style.text_color)
        self.chk_autofit.setChecked(bool(style.auto_fit))
        self.spn_max_auto.setValue(int(getattr(style, "max_auto_font_size", 96)))
        self.spn_font_size.setValue(int(style.font_size))
        self.chk_bold.setChecked(bool(style.bold))

        align_idx = {"center": 0, "left": 1, "right": 2}.get(style.alignment, 0)
        self.cmb_align.setCurrentIndex(align_idx)
        valign_idx = {"middle": 0, "top": 1, "bottom": 2}.get(style.vertical_alignment, 0)
        self.cmb_valign.setCurrentIndex(valign_idx)

        self.spn_line_spacing.setValue(float(style.line_spacing))
        self.spn_letter_spacing.setValue(float(style.letter_spacing))
        self.spn_margin_h.setValue(float(style.margin_left))
        self.spn_margin_v.setValue(float(style.margin_top))
        self.spn_offset_x.setValue(float(style.offset_x))
        self.spn_offset_y.setValue(float(style.offset_y))

        dim_idx = {"16:9": 0, "4:3": 1, "custom": 2}.get(dimensions.preset, 0)
        self.cmb_dim_preset.setCurrentIndex(dim_idx)
        self.spn_slide_w.setValue(float(dimensions.width_in))
        self.spn_slide_h.setValue(float(dimensions.height_in))
        self.spn_slide_w.setEnabled(dim_idx == 2)
        self.spn_slide_h.setEnabled(dim_idx == 2)

        self._blocking = False
        self._update_gradient_controls()
        self._update_autofit_controls()
        self._update_font_preview()

    def _set_color_button(self, btn: QPushButton, hex_color: str) -> None:
        c = QColor(hex_color)
        fg = "#000000" if c.lightness() > 135 else "#FFFFFF"
        btn.setText(hex_color.upper())
        btn.setStyleSheet(
            f"background-color: {hex_color}; color: {fg}; border: 1px solid #94A3B8; font-weight: 700;"
        )

    def _apply_bg_preset(
        self, bg_hex: str, text_hex: str, mode: str = "solid", grad_end: str = "#1E3A8A"
    ) -> None:
        self._style.background_mode = mode
        self._style.background_color = bg_hex
        self._style.gradient_end_color = grad_end
        self._style.text_color = text_hex
        self._blocking = True
        self.cmb_bg_mode.setCurrentIndex(1 if mode == "gradient" else 0)
        self._set_color_button(self.btn_bg_color, bg_hex)
        self._set_color_button(self.btn_grad_end, grad_end)
        self._set_color_button(self.btn_text_color, text_hex)
        self._blocking = False
        self._update_gradient_controls()
        self._emit_style()

    def _pick_bg_color(self) -> None:
        color = QColorDialog.getColor(QColor(self._style.background_color), self, "Select Background Colour")
        if color.isValid():
            self._style.background_color = color.name().upper()
            self._set_color_button(self.btn_bg_color, self._style.background_color)
            self._emit_style()

    def _pick_grad_end(self) -> None:
        color = QColorDialog.getColor(QColor(self._style.gradient_end_color), self, "Select Gradient End Colour")
        if color.isValid():
            self._style.gradient_end_color = color.name().upper()
            self._set_color_button(self.btn_grad_end, self._style.gradient_end_color)
            self._emit_style()

    def _pick_text_color(self) -> None:
        color = QColorDialog.getColor(QColor(self._style.text_color), self, "Select Text Colour")
        if color.isValid():
            self._style.text_color = color.name().upper()
            self._set_color_button(self.btn_text_color, self._style.text_color)
            self._emit_style()

    def _on_bg_mode_changed(self) -> None:
        self._update_gradient_controls()
        self._emit_style()

    def _update_gradient_controls(self) -> None:
        is_grad = self.cmb_bg_mode.currentIndex() == 1
        self.btn_grad_end.setEnabled(is_grad)
        self.spn_grad_angle.setEnabled(is_grad)

    def _on_autofit_toggled(self) -> None:
        self._update_autofit_controls()
        self._emit_style()

    def _update_autofit_controls(self) -> None:
        auto_on = self.chk_autofit.isChecked()
        self.spn_max_auto.setEnabled(auto_on)
        self.spn_font_size.setEnabled(not auto_on)

    def _on_encoding_changed(self) -> None:
        if self._blocking:
            return
        if self.cmb_encoding.currentIndex() == 0:
            idx = self.cmb_font.findText("Bamini", Qt.MatchFlag.MatchContains)
            if idx >= 0:
                self._blocking = True
                self.cmb_font.setCurrentIndex(idx)
                self._blocking = False
        else:
            def_tamil = self.font_manager.get_default_tamil_font()
            idx = self.cmb_font.findText(def_tamil)
            if idx >= 0:
                self._blocking = True
                self.cmb_font.setCurrentIndex(idx)
                self._blocking = False
        self._update_font_preview()
        self._emit_style()

    def _on_font_changed(self, fam: str) -> None:
        if self._blocking:
            return
        if self.font_manager.is_bamini_font(fam) and self.cmb_encoding.currentIndex() != 0:
            self._blocking = True
            self.cmb_encoding.setCurrentIndex(0)
            self._blocking = False
        self._update_font_preview()
        self._emit_style()

    def _update_font_preview(self) -> None:
        fam = self.cmb_font.currentText() or "Bamini"
        f = QFont(fam, 13)
        f.setBold(self.chk_bold.isChecked())
        self.lbl_font_preview.setFont(f)
        if self.cmb_encoding.currentIndex() == 0:
            self.lbl_font_preview.setText("jkpo; ghly; (Bamini)")
        else:
            self.lbl_font_preview.setText("தமிழ் பாடல் மாதிரி")

    def _import_font(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Import Custom Tamil Font", "", "Font Files (*.ttf *.otf)"
        )
        if not path:
            return
        ok, msg, families = self.font_manager.import_custom_font(path)
        if ok and families:
            self.refresh_font_list(select_family=families[0])
            self.font_imported.emit(families[0])
            self._emit_style()
            QMessageBox.information(self, "Font Imported", msg)
        else:
            QMessageBox.warning(self, "Font Import Failed", msg)

    def _collect_style(self) -> SlideStyle:
        align_map = {0: "center", 1: "left", 2: "right"}
        valign_map = {0: "middle", 1: "top", 2: "bottom"}
        return SlideStyle(
            background_mode="gradient" if self.cmb_bg_mode.currentIndex() == 1 else "solid",
            background_color=self._style.background_color,
            gradient_end_color=self._style.gradient_end_color,
            gradient_angle=self.spn_grad_angle.value(),
            text_color=self._style.text_color,
            font_family=self.cmb_font.currentText() or "Bamini",
            font_size=self.spn_font_size.value(),
            bold=self.chk_bold.isChecked(),
            alignment=align_map.get(self.cmb_align.currentIndex(), "center"),
            vertical_alignment=valign_map.get(self.cmb_valign.currentIndex(), "middle"),
            line_spacing=round(self.spn_line_spacing.value(), 2),
            letter_spacing=round(self.spn_letter_spacing.value(), 2),
            margin_left=round(self.spn_margin_h.value(), 2),
            margin_right=round(self.spn_margin_h.value(), 2),
            margin_top=round(self.spn_margin_v.value(), 2),
            margin_bottom=round(self.spn_margin_v.value(), 2),
            offset_x=round(self.spn_offset_x.value(), 2),
            offset_y=round(self.spn_offset_y.value(), 2),
            auto_fit=self.chk_autofit.isChecked(),
            max_auto_font_size=self.spn_max_auto.value(),
            encoding="bamini" if self.cmb_encoding.currentIndex() == 0 else "unicode",
        )

    def _emit_style(self) -> None:
        if self._blocking:
            return
        self._update_font_preview()
        self.style_changed.emit(self._collect_style(), self.chk_custom_slide.isChecked())

    def _on_dim_preset_changed(self, idx: int) -> None:
        if self._blocking:
            return
        self._blocking = True
        if idx == 0:
            self._dimensions = SlideDimensions.widescreen_16_9()
            self.spn_slide_w.setValue(13.333)
            self.spn_slide_h.setValue(7.5)
            self.spn_slide_w.setEnabled(False)
            self.spn_slide_h.setEnabled(False)
        elif idx == 1:
            self._dimensions = SlideDimensions.standard_4_3()
            self.spn_slide_w.setValue(10.0)
            self.spn_slide_h.setValue(7.5)
            self.spn_slide_w.setEnabled(False)
            self.spn_slide_h.setEnabled(False)
        else:
            self._dimensions = SlideDimensions(
                preset="custom",
                width_in=round(self.spn_slide_w.value(), 3),
                height_in=round(self.spn_slide_h.value(), 3),
            )
            self.spn_slide_w.setEnabled(True)
            self.spn_slide_h.setEnabled(True)
        self._blocking = False
        self.dimensions_changed.emit(self._dimensions)

    def _on_custom_dim_changed(self) -> None:
        if self._blocking or self.cmb_dim_preset.currentIndex() != 2:
            return
        self._dimensions = SlideDimensions(
            preset="custom",
            width_in=round(self.spn_slide_w.value(), 3),
            height_in=round(self.spn_slide_h.value(), 3),
        )
        self.dimensions_changed.emit(self._dimensions)
