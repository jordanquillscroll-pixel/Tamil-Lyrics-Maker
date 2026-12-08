"""Large Tamil Lyrics Editor view with automatic/manual splitting and Unicode<->Bamini converter."""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from ..core.splitter import MANUAL_BREAK_MARKER, split_lyrics_to_slides
from ..core.tamil_converter import (
    bamini_to_unicode,
    find_unconverted_tamil_chars,
    unicode_to_bamini,
)


class LyricsEditorView(QWidget):
    """Main lyrics input, splitting controls, and Unicode <-> Bamini preview panel."""

    generate_slides_requested = Signal(str, str, str, int, int)  # (name, raw_lyrics, mode, min_l, max_l)
    encoding_mode_requested = Signal(str)  # "unicode" | "bamini"

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 16)
        root.setSpacing(12)

        # Header row
        header = QHBoxLayout()
        title_col = QVBoxLayout()
        lbl_h = QLabel("Lyrics Editor")
        lbl_h.setProperty("class", "heading")
        lbl_sub = QLabel("Paste, type, or import Tamil lyrics. Insert [NEW SLIDE] for manual breaks or use automatic 4–6 line splitting.")
        lbl_sub.setProperty("class", "subheading")
        title_col.addWidget(lbl_h)
        title_col.addWidget(lbl_sub)
        header.addLayout(title_col, 1)

        self.btn_generate = QPushButton("Generate Slides  →")
        self.btn_generate.setProperty("class", "primary")
        self.btn_generate.setMinimumHeight(40)
        self.btn_generate.clicked.connect(self._on_generate_clicked)
        header.addWidget(self.btn_generate)
        root.addLayout(header)

        # Song title + Splitting controls bar
        bar = QFrame()
        bar.setProperty("class", "card")
        bar_lay = QHBoxLayout(bar)
        bar_lay.setContentsMargins(12, 10, 12, 10)
        bar_lay.setSpacing(10)

        bar_lay.addWidget(QLabel("Project Name:"))
        self.txt_name = QLineEdit("Untitled Song")
        self.txt_name.setMaximumWidth(240)
        bar_lay.addWidget(self.txt_name)

        bar_lay.addSpacing(10)
        bar_lay.addWidget(QLabel("Split Mode:"))
        self.cmb_mode = QComboBox()
        self.cmb_mode.addItems(["Mode A – Automatic (4–6 lines)", "Mode B – Manual ([NEW SLIDE])"])
        self.cmb_mode.currentIndexChanged.connect(self._update_stats)
        bar_lay.addWidget(self.cmb_mode)

        bar_lay.addWidget(QLabel("Min:"))
        self.spn_min = QSpinBox()
        self.spn_min.setRange(1, 12)
        self.spn_min.setValue(4)
        self.spn_min.valueChanged.connect(self._update_stats)
        bar_lay.addWidget(self.spn_min)

        bar_lay.addWidget(QLabel("Max:"))
        self.spn_max = QSpinBox()
        self.spn_max.setRange(1, 15)
        self.spn_max.setValue(6)
        self.spn_max.valueChanged.connect(self._update_stats)
        bar_lay.addWidget(self.spn_max)

        bar_lay.addStretch(1)
        self.lbl_stats = QLabel("0 lines • 0 slides")
        self.lbl_stats.setStyleSheet("font-weight: 700; color: #2563EB;")
        bar_lay.addWidget(self.lbl_stats)
        root.addWidget(bar)

        # Quick action buttons
        actions = QHBoxLayout()
        btn_import = QPushButton("Import TXT File")
        btn_import.clicked.connect(self.import_txt_file)
        btn_break = QPushButton("Insert [NEW SLIDE] Break")
        btn_break.clicked.connect(self._insert_slide_break)
        btn_b2u = QPushButton("Convert Bamini → Unicode")
        btn_b2u.setToolTip("Convert pasted legacy Bamini text into clean Tamil Unicode")
        btn_b2u.clicked.connect(self._convert_editor_bamini_to_unicode)
        btn_toggle_conv = QPushButton("Unicode ↔ Bamini Preview")
        btn_toggle_conv.setCheckable(True)
        btn_toggle_conv.toggled.connect(self._toggle_converter_panel)
        btn_clear = QPushButton("Clear")
        btn_clear.clicked.connect(self._clear_editor)

        actions.addWidget(btn_import)
        actions.addWidget(btn_break)
        actions.addWidget(btn_b2u)
        actions.addWidget(btn_toggle_conv)
        actions.addStretch(1)
        actions.addWidget(btn_clear)
        root.addLayout(actions)

        # Main Splitter: Large Lyrics Editor + Optional Unicode->Bamini Preview Drawer
        splitter = QSplitter(Qt.Orientation.Horizontal)

        self.txt_lyrics = QPlainTextEdit()
        self.txt_lyrics.setPlaceholderText(
            "Paste or type Tamil song lyrics here...\n\n"
            "Example:\n"
            "ஆண்டவரே என் ஆயன்\n"
            "எனக்குக் குறைவு ஏதுமில்லை\n"
            "பசும்புல் வெளியில் என்னை இளைப்பாறச் செய்கிறார்\n"
            "அமைதியான நீர்நிலைகளுக்கு அழைத்துச் செல்கிறார்\n\n"
            "Use [NEW SLIDE] anywhere to force a slide break."
        )
        editor_font = QFont("Noto Sans Tamil", 14)
        self.txt_lyrics.setFont(editor_font)
        self.txt_lyrics.textChanged.connect(self._on_text_changed)
        splitter.addWidget(self.txt_lyrics)

        # Right drawer: Unicode -> Bamini Conversion Preview (preserves original Unicode)
        self.conv_panel = QGroupBox("Unicode → Bamini Conversion Preview")
        conv_lay = QVBoxLayout(self.conv_panel)
        lbl_note = QLabel(
            "Original Unicode lyrics are always preserved in the editor on the left. "
            "Preview the exact Bamini encoding below before exporting with Bamini font."
        )
        lbl_note.setWordWrap(True)
        lbl_note.setProperty("class", "subheading")
        conv_lay.addWidget(lbl_note)

        self.lbl_conv_status = QLabel("Ready")
        self.lbl_conv_status.setStyleSheet("font-weight: 600; color: #059669;")
        conv_lay.addWidget(self.lbl_conv_status)

        self.txt_bamini_preview = QPlainTextEdit()
        self.txt_bamini_preview.setReadOnly(True)
        self.txt_bamini_preview.setFont(QFont("Consolas", 12))
        conv_lay.addWidget(self.txt_bamini_preview, 1)

        conv_btns = QHBoxLayout()
        btn_use_bamini = QPushButton("Use Bamini for Export")
        btn_use_bamini.setProperty("class", "primary")
        btn_use_bamini.clicked.connect(lambda: self.encoding_mode_requested.emit("bamini"))
        btn_use_unicode = QPushButton("Use Unicode for Export")
        btn_use_unicode.clicked.connect(lambda: self.encoding_mode_requested.emit("unicode"))
        conv_btns.addWidget(btn_use_bamini)
        conv_btns.addWidget(btn_use_unicode)
        conv_lay.addLayout(conv_btns)

        self.conv_panel.setVisible(False)
        splitter.addWidget(self.conv_panel)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)
        root.addWidget(splitter, 1)

    def load_project_fields(self, name: str, raw_lyrics: str, mode: str, min_l: int, max_l: int) -> None:
        self.txt_name.setText(name or "Untitled Song")
        self.txt_lyrics.setPlainText(raw_lyrics or "")
        self.cmb_mode.setCurrentIndex(1 if mode == "manual" else 0)
        self.spn_min.setValue(max(1, int(min_l)))
        self.spn_max.setValue(max(1, int(max_l)))
        self._update_stats()
        self._refresh_bamini_preview()

    def get_current_fields(self):
        mode = "manual" if self.cmb_mode.currentIndex() == 1 else "auto"
        return (
            self.txt_name.text().strip() or "Untitled Song",
            self.txt_lyrics.toPlainText(),
            mode,
            self.spn_min.value(),
            self.spn_max.value(),
        )

    def import_txt_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Import Lyrics TXT File", "", "Text Files (*.txt);;All Files (*)")
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8-sig") as fh:
                content = fh.read()
        except UnicodeDecodeError:
            with open(path, "r", encoding="latin-1") as fh:
                content = fh.read()
        except Exception as exc:
            QMessageBox.critical(self, "Import Failed", f"Could not read file:\n{exc}")
            return

        self.txt_lyrics.setPlainText(content)
        import os
        stem = os.path.splitext(os.path.basename(path))[0]
        if stem and (not self.txt_name.text().strip() or self.txt_name.text().strip() == "Untitled Song"):
            self.txt_name.setText(stem)

    def _insert_slide_break(self) -> None:
        cursor = self.txt_lyrics.textCursor()
        cursor.insertText(f"\n{MANUAL_BREAK_MARKER}\n")
        self.txt_lyrics.setFocus()

    def _convert_editor_bamini_to_unicode(self) -> None:
        raw = self.txt_lyrics.toPlainText()
        if not raw.strip():
            return
        converted = bamini_to_unicode(raw)
        self.txt_lyrics.setPlainText(converted)
        QMessageBox.information(
            self,
            "Converted to Unicode",
            "Bamini text has been converted to Tamil Unicode in the editor.",
        )

    def _toggle_converter_panel(self, checked: bool) -> None:
        self.conv_panel.setVisible(checked)
        if checked:
            self._refresh_bamini_preview()

    def _clear_editor(self) -> None:
        if not self.txt_lyrics.toPlainText().strip():
            return
        reply = QMessageBox.question(
            self,
            "Clear Lyrics",
            "Clear all text in the lyrics editor?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.txt_lyrics.clear()

    def _on_text_changed(self) -> None:
        self._update_stats()
        if self.conv_panel.isVisible():
            self._refresh_bamini_preview()

    def _update_stats(self) -> None:
        text = self.txt_lyrics.toPlainText()
        non_empty = [ln for ln in text.splitlines() if ln.strip() and MANUAL_BREAK_MARKER.lower() not in ln.lower()]
        mode = "manual" if self.cmb_mode.currentIndex() == 1 else "auto"
        slides = split_lyrics_to_slides(text, mode=mode, min_lines=self.spn_min.value(), max_lines=self.spn_max.value())
        self.lbl_stats.setText(f"{len(non_empty)} lines  •  {len(slides)} slides")

    def _refresh_bamini_preview(self) -> None:
        raw = self.txt_lyrics.toPlainText()
        bam = unicode_to_bamini(raw)
        self.txt_bamini_preview.setPlainText(bam)
        unconverted = find_unconverted_tamil_chars(bam)
        if unconverted:
            self.lbl_conv_status.setText(f"Warning: {len(unconverted)} unconverted characters: {' '.join(unconverted)}")
            self.lbl_conv_status.setStyleSheet("font-weight: 600; color: #DC2626;")
        else:
            self.lbl_conv_status.setText("100% clean Bamini mapping (0 unconverted Tamil characters)")
            self.lbl_conv_status.setStyleSheet("font-weight: 600; color: #059669;")

    def _on_generate_clicked(self) -> None:
        name, raw, mode, min_l, max_l = self.get_current_fields()
        if not raw.strip():
            QMessageBox.information(self, "No Lyrics", "Please paste or type song lyrics before generating slides.")
            return
        if min_l > max_l:
            max_l = min_l
            self.spn_max.setValue(max_l)
        self.generate_slides_requested.emit(name, raw, mode, min_l, max_l)
