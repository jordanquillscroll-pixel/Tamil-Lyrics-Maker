"""Application Settings view (theme, defaults, autosave, presentation, custom fonts)."""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ..core.font_manager import FontManager
from ..core.project_manager import AppSettings


class SettingsView(QScrollArea):
    """Application preferences and custom Tamil font library manager."""

    settings_saved = Signal(AppSettings)
    fonts_updated = Signal()

    def __init__(self, font_manager: FontManager, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.font_manager = font_manager
        self._settings = AppSettings()

        self.setWidgetResizable(True)
        self.setFrameShape(QScrollArea.Shape.NoFrame)

        container = QWidget()
        self.setWidget(container)
        root = QVBoxLayout(container)
        root.setContentsMargins(24, 20, 24, 24)
        root.setSpacing(14)

        lbl_h = QLabel("Settings")
        lbl_h.setProperty("class", "heading")
        root.addWidget(lbl_h)

        # Appearance & Defaults
        app_box = QGroupBox("Appearance & Lyric Splitting Defaults")
        app_form = QFormLayout(app_box)

        self.cmb_theme = QComboBox()
        self.cmb_theme.addItems(["Light Theme", "Dark Theme"])
        app_form.addRow("Interface Theme:", self.cmb_theme)

        self.spn_min = QSpinBox()
        self.spn_min.setRange(1, 12)
        app_form.addRow("Default Min Lines / Slide:", self.spn_min)

        self.spn_max = QSpinBox()
        self.spn_max.setRange(1, 15)
        app_form.addRow("Default Max Lines / Slide:", self.spn_max)
        root.addWidget(app_box)

        # Presentation
        pres_box = QGroupBox("Presentation Mode")
        pres_form = QFormLayout(pres_box)
        self.chk_transitions = QCheckBox("Enable smooth fade transitions between slides")
        pres_form.addRow(self.chk_transitions)

        self.spn_auto_adv = QSpinBox()
        self.spn_auto_adv.setRange(0, 120)
        self.spn_auto_adv.setSuffix(" sec (0 = manual)")
        pres_form.addRow("Auto-Advance Timer:", self.spn_auto_adv)
        root.addWidget(pres_box)

        # Autosave & Backup
        save_box = QGroupBox("Autosave & Backup")
        save_form = QFormLayout(save_box)
        self.chk_autosave = QCheckBox("Automatically save recovery copy")
        save_form.addRow(self.chk_autosave)

        self.spn_interval = QSpinBox()
        self.spn_interval.setRange(10, 600)
        self.spn_interval.setSuffix(" sec")
        save_form.addRow("Autosave Interval:", self.spn_interval)

        bk_row = QHBoxLayout()
        self.txt_backup_dir = QLineEdit()
        btn_browse = QPushButton("Browse...")
        btn_browse.clicked.connect(self._browse_backup)
        bk_row.addWidget(self.txt_backup_dir, 1)
        bk_row.addWidget(btn_browse)
        save_form.addRow("PPTX Backup Folder:", bk_row)
        root.addWidget(save_box)

        # Custom Tamil Fonts
        font_box = QGroupBox("Imported Custom Tamil Fonts (.TTF / .OTF)")
        font_lay = QVBoxLayout(font_box)
        self.lst_fonts = QListWidget()
        self.lst_fonts.setMaximumHeight(110)
        font_lay.addWidget(self.lst_fonts)
        btn_imp = QPushButton("Import Custom TTF / OTF Font...")
        btn_imp.clicked.connect(self._import_font)
        font_lay.addWidget(btn_imp)
        root.addWidget(font_box)

        # Save Button
        btn_save = QPushButton("Save Settings")
        btn_save.setProperty("class", "primary")
        btn_save.setMinimumHeight(40)
        btn_save.clicked.connect(self._on_save)
        root.addWidget(btn_save)
        root.addStretch(1)

    def load_settings(self, settings: AppSettings) -> None:
        self._settings = AppSettings.from_dict(settings.to_dict())
        self.cmb_theme.setCurrentIndex(1 if settings.theme == "dark" else 0)
        self.spn_min.setValue(settings.default_min_lines)
        self.spn_max.setValue(settings.default_max_lines)
        self.chk_transitions.setChecked(settings.presentation_transitions)
        self.spn_auto_adv.setValue(settings.presentation_auto_advance_sec)
        self.chk_autosave.setChecked(settings.autosave_enabled)
        self.spn_interval.setValue(settings.autosave_interval_sec)
        self.txt_backup_dir.setText(settings.backup_folder)
        self._refresh_custom_fonts()

    def _refresh_custom_fonts(self) -> None:
        self.lst_fonts.clear()
        custom = self.font_manager.list_custom_fonts()
        if not custom:
            self.lst_fonts.addItem("No custom fonts imported yet. Click below to add Bamini or any TTF/OTF font.")
        else:
            for fam, path in custom.items():
                self.lst_fonts.addItem(f"{fam}  ({path})")

    def _browse_backup(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Select Backup Folder", self.txt_backup_dir.text())
        if folder:
            self.txt_backup_dir.setText(folder)

    def _import_font(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Import Custom Tamil Font", "", "Font Files (*.ttf *.otf)")
        if not path:
            return
        ok, msg, _ = self.font_manager.import_custom_font(path)
        if ok:
            self._refresh_custom_fonts()
            self.fonts_updated.emit()
            QMessageBox.information(self, "Font Imported", msg)
        else:
            QMessageBox.warning(self, "Import Failed", msg)

    def _on_save(self) -> None:
        self._settings.theme = "dark" if self.cmb_theme.currentIndex() == 1 else "light"
        self._settings.default_min_lines = self.spn_min.value()
        self._settings.default_max_lines = max(self.spn_min.value(), self.spn_max.value())
        self._settings.presentation_transitions = self.chk_transitions.isChecked()
        self._settings.presentation_auto_advance_sec = self.spn_auto_adv.value()
        self._settings.autosave_enabled = self.chk_autosave.isChecked()
        self._settings.autosave_interval_sec = self.spn_interval.value()
        self._settings.backup_folder = self.txt_backup_dir.text().strip() or self._settings.backup_folder
        self.settings_saved.emit(self._settings)
        QMessageBox.information(self, "Settings Saved", "Application settings have been updated.")
