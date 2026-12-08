"""Main desktop application window for Tamil Lyrics PPT Maker."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path
from typing import List, Optional

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction, QFont, QIcon, QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QStackedWidget,
    QStatusBar,
    QToolBar,
    QVBoxLayout,
    QWidget,
)

from .. import APP_NAME, __version__
from ..core.font_manager import FontManager
from ..core.models import ProjectData, SlideDimensions, SlideItem, SlideStyle
from ..core.pptx_exporter import export_project_to_pptx
from ..core.pptx_importer import import_pptx_to_project
from ..core.project_manager import PROJECT_EXTENSION, AppSettings, ProjectManager
from ..core.splitter import merge_two_slides, split_lyrics_to_slides, split_single_slide
from ..remote.server import RemoteServerBridge
from .design_panel import DesignPanel
from .home_view import HomeView
from .lyrics_editor_view import LyricsEditorView
from .presentation_window import PresentationWindow
from .remote_view import RemoteView
from .settings_view import SettingsView
from .slide_canvas import SlideCanvas
from .theme import get_theme_qss


def _resource_path(relative: str) -> Path:
    """Resolve resource path both in development and inside PyInstaller bundle."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2]))
    return base / relative


class SlideThumbListWidget(QListWidget):
    """Draggable slide thumbnail list that emits when slides are reordered."""

    def __init__(self, on_reordered, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._on_reordered = on_reordered
        self.setDragDropMode(QListWidget.DragDropMode.InternalMove)
        self.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.setSelectionMode(QListWidget.SelectionMode.SingleSelection)

    def dropEvent(self, event) -> None:  # noqa: N802
        super().dropEvent(event)
        self._on_reordered()


class MainWindow(QMainWindow):
    """Primary desktop window integrating all workflows, preview, export, presentation, and phone remote."""

    MAX_UNDO = 50

    def __init__(self, project_manager: Optional[ProjectManager] = None) -> None:
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} v{__version__}")
        self.resize(1360, 840)

        icon_path = _resource_path("assets/app_icon.png")
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))

        self.project_manager = project_manager or ProjectManager()
        self.font_manager = FontManager(bundled_fonts_dir=_resource_path("assets/fonts"))
        self.remote_server = RemoteServerBridge()
        self.presentation_win = PresentationWindow(self)

        self.project = self._create_blank_project()
        self.current_file_path: Optional[Path] = None
        self.current_slide_idx: int = 0
        self._dirty: bool = False
        self._screen_mode: str = "normal"
        self._presenting: bool = False
        self._blocking_slide_edit: bool = False

        # Undo / Redo snapshot stacks
        self._undo_stack: List[ProjectData] = []
        self._redo_stack: List[ProjectData] = []

        self._build_toolbar()
        self._build_ui()
        self._connect_signals()
        self._apply_theme(self.project_manager.settings.theme)

        # Autosave timer
        self._autosave_timer = QTimer(self)
        self._autosave_timer.timeout.connect(self._perform_autosave)
        self._configure_autosave()

        self._refresh_all_views()
        self.setStatusBar(QStatusBar())
        self.statusBar().showMessage("Ready — Offline Desktop Mode")

    # ------------------------------------------------------------------
    # Construction
    # ------------------------------------------------------------------
    def _create_blank_project(self) -> ProjectData:
        s = self.project_manager.settings
        default_font = self.font_manager.get_default_tamil_font()
        proj = ProjectData(
            name="Untitled Song",
            min_lines_per_slide=s.default_min_lines,
            max_lines_per_slide=s.default_max_lines,
            default_style=SlideStyle(font_family=default_font),
        )
        return proj

    def _build_toolbar(self) -> None:
        tb = QToolBar("Main Toolbar")
        tb.setMovable(False)
        self.addToolBar(tb)

        act_new = QAction("New Song", self)
        act_new.setShortcut(QKeySequence.StandardKey.New)
        act_new.triggered.connect(self.action_new_song)
        tb.addAction(act_new)

        act_open = QAction("Open", self)
        act_open.setShortcut(QKeySequence.StandardKey.Open)
        act_open.triggered.connect(self.action_open_project)
        tb.addAction(act_open)

        act_imp_pptx = QAction("Import PPTX", self)
        act_imp_pptx.triggered.connect(self.action_import_pptx)
        tb.addAction(act_imp_pptx)

        act_save = QAction("Save", self)
        act_save.setShortcut(QKeySequence.StandardKey.Save)
        act_save.triggered.connect(self.action_save_project)
        tb.addAction(act_save)

        tb.addSeparator()

        self.act_undo = QAction("Undo", self)
        self.act_undo.setShortcut(QKeySequence.StandardKey.Undo)
        self.act_undo.triggered.connect(self.action_undo)
        tb.addAction(self.act_undo)

        self.act_redo = QAction("Redo", self)
        self.act_redo.setShortcut(QKeySequence.StandardKey.Redo)
        self.act_redo.triggered.connect(self.action_redo)
        tb.addAction(self.act_redo)

        tb.addSeparator()

        act_export = QAction("Export PPTX", self)
        act_export.setShortcut("Ctrl+E")
        act_export.triggered.connect(lambda: self.action_export_pptx(with_backup=False))
        tb.addAction(act_export)

        act_export_bk = QAction("Export + Backup", self)
        act_export_bk.triggered.connect(lambda: self.action_export_pptx(with_backup=True))
        tb.addAction(act_export_bk)

        act_present = QAction("Present (F5)", self)
        act_present.setShortcut("F5")
        act_present.triggered.connect(self.action_start_presentation)
        tb.addAction(act_present)

        tb.addSeparator()

        act_theme = QAction("Toggle Theme", self)
        act_theme.triggered.connect(self.action_toggle_theme)
        tb.addAction(act_theme)

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        main_lay = QHBoxLayout(central)
        main_lay.setContentsMargins(0, 0, 0, 0)
        main_lay.setSpacing(0)

        # Left Navigation Sidebar
        sidebar = QFrame()
        sidebar.setObjectName("NavSidebar")
        sidebar.setFixedWidth(186)
        nav_lay = QVBoxLayout(sidebar)
        nav_lay.setContentsMargins(10, 14, 10, 14)
        nav_lay.setSpacing(6)

        lbl_brand = QLabel("Tamil Lyrics\nPPT Maker")
        lbl_brand.setStyleSheet("font-size: 16px; font-weight: 800; padding: 4px 6px 10px 6px;")
        nav_lay.addWidget(lbl_brand)

        self._nav_buttons: dict[str, QPushButton] = {}
        nav_items = [
            ("home", "Home"),
            ("new", "New Song"),
            ("lyrics", "Lyrics Editor"),
            ("designer", "Slide Designer"),
            ("present", "Presentation"),
            ("remote", "Phone Remote"),
            ("settings", "Settings"),
        ]
        for key, label in nav_items:
            btn = QPushButton(label)
            btn.setProperty("class", "navBtn")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _=False, k=key: self._on_nav_clicked(k))
            nav_lay.addWidget(btn)
            self._nav_buttons[key] = btn

        nav_lay.addStretch(1)
        self.lbl_remote_badge = QLabel("Remote: Offline")
        self.lbl_remote_badge.setStyleSheet("font-size: 11px; color: #64748B; padding: 6px;")
        nav_lay.addWidget(self.lbl_remote_badge)

        main_lay.addWidget(sidebar)

        # Stacked Central Content
        self.stack = QStackedWidget()
        main_lay.addWidget(self.stack, 1)

        # 0: Home
        self.home_view = HomeView()
        self.stack.addWidget(self.home_view)

        # 1: Lyrics Editor
        self.lyrics_view = LyricsEditorView()
        self.stack.addWidget(self.lyrics_view)

        # 2: Slide Designer (3-pane: Thumbnails | Live Preview + Slide Editor | Design Panel)
        self.designer_page = self._build_designer_page()
        self.stack.addWidget(self.designer_page)

        # 3: Phone Remote
        self.remote_view = RemoteView(self.remote_server)
        self.stack.addWidget(self.remote_view)

        # 4: Settings
        self.settings_view = SettingsView(self.font_manager)
        self.stack.addWidget(self.settings_view)

        self._set_active_nav("home")

    def _build_designer_page(self) -> QWidget:
        page = QWidget()
        lay = QHBoxLayout(page)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(8)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Left Pane: Slide Thumbnails & Slide Actions
        left_panel = QFrame()
        left_panel.setProperty("class", "card")
        left_panel.setMinimumWidth(210)
        left_panel.setMaximumWidth(280)
        left_lay = QVBoxLayout(left_panel)
        left_lay.setContentsMargins(8, 8, 8, 8)
        left_lay.setSpacing(6)

        self.lbl_slide_count = QLabel("Slides (0)")
        self.lbl_slide_count.setStyleSheet("font-weight: 700; font-size: 14px;")
        left_lay.addWidget(self.lbl_slide_count)

        self.thumb_list = SlideThumbListWidget(self._on_slides_drag_reordered)
        self.thumb_list.currentRowChanged.connect(self._on_slide_selected)
        left_lay.addWidget(self.thumb_list, 1)

        # Compact slide manipulation buttons
        row1 = QHBoxLayout()
        btn_add = QPushButton("+ Add")
        btn_add.clicked.connect(self.action_add_slide)
        btn_dup = QPushButton("Duplicate")
        btn_dup.clicked.connect(self.action_duplicate_slide)
        btn_del = QPushButton("Delete")
        btn_del.clicked.connect(self.action_delete_slide)
        row1.addWidget(btn_add)
        row1.addWidget(btn_dup)
        row1.addWidget(btn_del)
        left_lay.addLayout(row1)

        row2 = QHBoxLayout()
        btn_up = QPushButton("▲ Up")
        btn_up.clicked.connect(lambda: self.action_move_slide(-1))
        btn_dn = QPushButton("▼ Down")
        btn_dn.clicked.connect(lambda: self.action_move_slide(1))
        row2.addWidget(btn_up)
        row2.addWidget(btn_dn)
        left_lay.addLayout(row2)

        row3 = QHBoxLayout()
        btn_merge = QPushButton("Merge Next")
        btn_merge.clicked.connect(self.action_merge_with_next)
        btn_split = QPushButton("Split Slide")
        btn_split.clicked.connect(self.action_split_current_slide)
        row3.addWidget(btn_merge)
        row3.addWidget(btn_split)
        left_lay.addLayout(row3)

        splitter.addWidget(left_panel)

        # Center Pane: Live Preview Canvas + Direct Slide Lyrics Editor
        center_panel = QWidget()
        center_lay = QVBoxLayout(center_panel)
        center_lay.setContentsMargins(4, 0, 4, 0)
        center_lay.setSpacing(8)

        # Top action strip above preview
        top_strip = QHBoxLayout()
        self.lbl_current_slide_hdr = QLabel("Slide 0 of 0")
        self.lbl_current_slide_hdr.setStyleSheet("font-weight: 700; font-size: 14px;")
        top_strip.addWidget(self.lbl_current_slide_hdr)
        top_strip.addStretch(1)

        btn_pres = QPushButton("Present Full Screen (F5)")
        btn_pres.setProperty("class", "success")
        btn_pres.clicked.connect(self.action_start_presentation)
        btn_exp = QPushButton("Export PPTX")
        btn_exp.setProperty("class", "primary")
        btn_exp.clicked.connect(lambda: self.action_export_pptx(with_backup=False))
        top_strip.addWidget(btn_pres)
        top_strip.addWidget(btn_exp)
        center_lay.addLayout(top_strip)

        self.live_canvas = SlideCanvas()
        center_lay.addWidget(self.live_canvas, 3)

        # Per-slide lyrics editor box
        lbl_edit = QLabel("Selected Slide Lyrics (Unicode Tamil — edits update preview immediately):")
        lbl_edit.setProperty("class", "subheading")
        center_lay.addWidget(lbl_edit)

        self.txt_slide_editor = QPlainTextEdit()
        self.txt_slide_editor.setMaximumHeight(155)
        self.txt_slide_editor.setFont(QFont("Noto Sans Tamil", 13))
        self.txt_slide_editor.textChanged.connect(self._on_slide_text_edited)
        center_lay.addWidget(self.txt_slide_editor, 1)

        splitter.addWidget(center_panel)

        # Right Pane: Design Customization Panel
        self.design_panel = DesignPanel(self.font_manager)
        splitter.addWidget(self.design_panel)

        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 3)
        splitter.setStretchFactor(2, 1)
        lay.addWidget(splitter, 1)
        return page

    def _connect_signals(self) -> None:
        # Home view
        self.home_view.new_song_requested.connect(self.action_new_song)
        self.home_view.open_project_requested.connect(self.action_open_project)
        self.home_view.import_pptx_requested.connect(self.action_import_pptx)
        self.home_view.import_txt_requested.connect(self._import_txt_from_home)
        self.home_view.open_recent_requested.connect(self.load_project_from_path)
        self.home_view.open_remote_requested.connect(lambda: self._on_nav_clicked("remote"))

        # Lyrics editor
        self.lyrics_view.generate_slides_requested.connect(self._on_generate_slides)
        self.lyrics_view.encoding_mode_requested.connect(self._on_encoding_mode_changed)

        # Design panel
        self.design_panel.style_changed.connect(self._on_style_changed)
        self.design_panel.apply_to_all_requested.connect(self._on_apply_style_to_all)
        self.design_panel.dimensions_changed.connect(self._on_dimensions_changed)

        # Presentation window
        self.presentation_win.slide_changed.connect(self._on_presentation_slide_changed)
        self.presentation_win.presentation_closed.connect(self._on_presentation_closed)
        self.presentation_win.screen_mode_changed.connect(self._on_presentation_screen_mode)

        # Remote server
        self.remote_server.command_received.connect(self._on_remote_command)
        self.remote_server.clients_changed.connect(self._on_remote_clients_changed)
        self.remote_server.server_status_changed.connect(self._on_remote_status_changed)

        # Settings
        self.settings_view.settings_saved.connect(self._on_settings_saved)
        self.settings_view.fonts_updated.connect(self.design_panel.refresh_font_list)

    # ------------------------------------------------------------------
    # Navigation & Themes
    # ------------------------------------------------------------------
    def _on_nav_clicked(self, key: str) -> None:
        if key == "new":
            self.action_new_song()
            return
        if key == "present":
            self.action_start_presentation()
            return
        index_map = {"home": 0, "lyrics": 1, "designer": 2, "remote": 3, "settings": 4}
        if key in index_map:
            self.stack.setCurrentIndex(index_map[key])
            self._set_active_nav(key)
            if key == "home":
                self.home_view.set_recent_projects(self.project_manager.get_existing_recent_projects())
            elif key == "settings":
                self.settings_view.load_settings(self.project_manager.settings)

    def _set_active_nav(self, active_key: str) -> None:
        for k, btn in self._nav_buttons.items():
            btn.setProperty("active", k == active_key)
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    def _apply_theme(self, theme_name: str) -> None:
        app = QApplication.instance()
        if app is not None:
            app.setStyleSheet(get_theme_qss(theme_name))

    def action_toggle_theme(self) -> None:
        cur = self.project_manager.settings.theme
        nxt = "dark" if cur == "light" else "light"
        self.project_manager.settings.theme = nxt
        self.project_manager.save_settings()
        self._apply_theme(nxt)

    # ------------------------------------------------------------------
    # Undo / Redo
    # ------------------------------------------------------------------
    def _push_undo(self) -> None:
        self._undo_stack.append(self.project.clone())
        if len(self._undo_stack) > self.MAX_UNDO:
            self._undo_stack.pop(0)
        self._redo_stack.clear()
        self._dirty = True
        self._update_undo_actions()

    def _update_undo_actions(self) -> None:
        self.act_undo.setEnabled(bool(self._undo_stack))
        self.act_redo.setEnabled(bool(self._redo_stack))

    def action_undo(self) -> None:
        if not self._undo_stack:
            return
        self._redo_stack.append(self.project.clone())
        self.project = self._undo_stack.pop()
        self._refresh_all_views()
        self._update_undo_actions()
        self._sync_remote_state()

    def action_redo(self) -> None:
        if not self._redo_stack:
            return
        self._undo_stack.append(self.project.clone())
        self.project = self._redo_stack.pop()
        self._refresh_all_views()
        self._update_undo_actions()
        self._sync_remote_state()

    # ------------------------------------------------------------------
    # Project Lifecycle & Recovery
    # ------------------------------------------------------------------
    def check_crash_recovery(self) -> None:
        if not self.project_manager.has_recovery_data():
            return
        reply = QMessageBox.question(
            self,
            "Recover Unsaved Work",
            "An autosaved recovery project was found from a previous session. Do you want to restore it?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            recovered = self.project_manager.load_recovery_data()
            if recovered:
                proj, linked = recovered
                self.project = proj
                self.current_file_path = Path(linked) if linked else None
                self.current_slide_idx = 0
                self._refresh_all_views()
                self._on_nav_clicked("designer" if self.project.slides else "lyrics")
                self.statusBar().showMessage("Recovered unsaved project.")
        else:
            self.project_manager.clear_recovery_data()

    def _configure_autosave(self) -> None:
        s = self.project_manager.settings
        if s.autosave_enabled:
            self._autosave_timer.start(max(10, int(s.autosave_interval_sec)) * 1000)
        else:
            self._autosave_timer.stop()

    def _perform_autosave(self) -> None:
        if not self._dirty:
            return
        try:
            self.project_manager.write_autosave(
                self.project, str(self.current_file_path) if self.current_file_path else None
            )
            self.statusBar().showMessage("Autosaved recovery copy", 3000)
        except Exception:
            pass

    def action_new_song(self) -> None:
        self._push_undo()
        self.project = self._create_blank_project()
        self.current_file_path = None
        self.current_slide_idx = 0
        self._dirty = False
        self._refresh_all_views()
        self._on_nav_clicked("lyrics")
        self.statusBar().showMessage("Started new song project")

    def _import_txt_from_home(self) -> None:
        self._on_nav_clicked("lyrics")
        self.lyrics_view.import_txt_file()

    def action_open_project(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Open Project", "", f"Tamil Lyrics Project (*{PROJECT_EXTENSION});;All Files (*)"
        )
        if path:
            self.load_project_from_path(path)

    def load_project_from_path(self, path: str) -> None:
        try:
            proj = self.project_manager.load_project(path)
        except Exception as exc:
            QMessageBox.critical(self, "Open Failed", f"Could not open project:\n{exc}")
            return
        self.project = proj
        self.current_file_path = Path(path)
        self.current_slide_idx = 0
        self._undo_stack.clear()
        self._redo_stack.clear()
        self._dirty = False
        self._refresh_all_views()
        self._on_nav_clicked("designer" if self.project.slides else "lyrics")
        self.statusBar().showMessage(f"Opened {self.current_file_path.name}")

    def action_import_pptx(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Import Existing PowerPoint", "", "PowerPoint Presentation (*.pptx);;All Files (*)"
        )
        if not path:
            return
        try:
            proj = import_pptx_to_project(
                path, default_font=self.font_manager.get_default_tamil_font()
            )
        except Exception as exc:
            QMessageBox.critical(self, "Import Failed", f"Could not import PowerPoint file:\n{exc}")
            return

        if not proj.slides:
            QMessageBox.information(self, "Empty Presentation", "No slides were found in this PPTX file.")
            return

        self._push_undo()
        self.project = proj
        self.current_file_path = None
        self.current_slide_idx = 0
        self._dirty = True
        self._refresh_all_views()
        self._on_nav_clicked("designer")
        self.statusBar().showMessage(f"Imported {len(proj.slides)} slides from {Path(path).name}")

    def action_save_project(self) -> bool:
        # Pull latest lyrics editor fields if user edited there
        name, raw, mode, min_l, max_l = self.lyrics_view.get_current_fields()
        self.project.name = name
        self.project.raw_lyrics = raw
        self.project.split_mode = mode
        self.project.min_lines_per_slide = min_l
        self.project.max_lines_per_slide = max_l

        target = self.current_file_path
        if target is None:
            suggested = f"{self.project.name or 'Untitled_Song'}{PROJECT_EXTENSION}"
            chosen, _ = QFileDialog.getSaveFileName(
                self, "Save Project", suggested, f"Tamil Lyrics Project (*{PROJECT_EXTENSION})"
            )
            if not chosen:
                return False
            target = Path(chosen)

        try:
            saved = self.project_manager.save_project(self.project, target)
            self.current_file_path = saved
            self._dirty = False
            self.project_manager.clear_recovery_data()
            self.setWindowTitle(f"{APP_NAME} — {saved.name}")
            self.statusBar().showMessage(f"Saved project to {saved}")
            return True
        except Exception as exc:
            QMessageBox.critical(self, "Save Failed", f"Could not save project:\n{exc}")
            return False

    # ------------------------------------------------------------------
    # Lyrics Generation & Slide Editing
    # ------------------------------------------------------------------
    def _on_generate_slides(self, name: str, raw: str, mode: str, min_l: int, max_l: int) -> None:
        self._push_undo()
        self.project.name = name
        self.project.raw_lyrics = raw
        self.project.split_mode = mode
        self.project.min_lines_per_slide = min_l
        self.project.max_lines_per_slide = max_l
        self.project.slides = split_lyrics_to_slides(raw, mode=mode, min_lines=min_l, max_lines=max_l)
        self.current_slide_idx = 0
        self._refresh_designer_views()
        self._on_nav_clicked("designer")
        self._sync_remote_state()
        self.statusBar().showMessage(f"Generated {len(self.project.slides)} lyric-only slides")

    def _on_encoding_mode_changed(self, enc: str) -> None:
        self._push_undo()
        self.project.default_style.encoding = enc
        if enc == "bamini":
            self.project.default_style.font_family = "Bamini"
        else:
            self.project.default_style.font_family = self.font_manager.get_default_tamil_font()
        for s in self.project.slides:
            if s.use_custom_style and s.style_override:
                s.style_override.encoding = enc
        self._refresh_designer_views()
        self.statusBar().showMessage(f"Export encoding set to: {enc.upper()}")

    def _refresh_all_views(self) -> None:
        self.home_view.set_recent_projects(self.project_manager.get_existing_recent_projects())
        self.lyrics_view.load_project_fields(
            self.project.name,
            self.project.raw_lyrics,
            self.project.split_mode,
            self.project.min_lines_per_slide,
            self.project.max_lines_per_slide,
        )
        self._refresh_designer_views()
        self._update_undo_actions()
        self._sync_remote_state()

    def _refresh_designer_views(self) -> None:
        self.thumb_list.blockSignals(True)
        self.thumb_list.clear()
        for i, slide in enumerate(self.project.slides):
            first_lines = " / ".join(ln.strip() for ln in slide.unicode_text.splitlines()[:2] if ln.strip())
            preview_txt = (first_lines[:34] + "…") if len(first_lines) > 34 else (first_lines or "(Empty slide)")
            marker = " ★" if slide.use_custom_style else ""
            item = QListWidgetItem(f"{i + 1}. {preview_txt}{marker}")
            item.setData(Qt.ItemDataRole.UserRole, slide.id)
            self.thumb_list.addItem(item)

        total = len(self.project.slides)
        self.lbl_slide_count.setText(f"Slides ({total})")
        if total > 0:
            self.current_slide_idx = max(0, min(self.current_slide_idx, total - 1))
            self.thumb_list.setCurrentRow(self.current_slide_idx)
        else:
            self.current_slide_idx = 0
        self.thumb_list.blockSignals(False)

        self._load_current_slide_into_center_and_panel()

    def _load_current_slide_into_center_and_panel(self) -> None:
        total = len(self.project.slides)
        if total == 0:
            self.lbl_current_slide_hdr.setText("No slides — Go to Lyrics Editor to generate slides")
            self.live_canvas.set_slide_data(None, self.project.default_style, self.project.dimensions)
            self._blocking_slide_edit = True
            self.txt_slide_editor.setPlainText("")
            self.txt_slide_editor.setEnabled(False)
            self._blocking_slide_edit = False
            self.design_panel.load_from_state(self.project.default_style, False, self.project.dimensions)
            return

        slide = self.project.slides[self.current_slide_idx]
        self.lbl_current_slide_hdr.setText(f"Slide {self.current_slide_idx + 1} of {total}")
        self.live_canvas.set_slide_data(slide, self.project.default_style, self.project.dimensions)

        self._blocking_slide_edit = True
        self.txt_slide_editor.setEnabled(True)
        if self.txt_slide_editor.toPlainText() != slide.unicode_text:
            self.txt_slide_editor.setPlainText(slide.unicode_text)
        self._blocking_slide_edit = False

        eff_style = slide.effective_style(self.project.default_style)
        self.design_panel.load_from_state(eff_style, slide.use_custom_style, self.project.dimensions)

    def _on_slide_selected(self, row: int) -> None:
        if 0 <= row < len(self.project.slides):
            self.current_slide_idx = row
            self._load_current_slide_into_center_and_panel()
            self._sync_remote_state()

    def _on_slide_text_edited(self) -> None:
        if self._blocking_slide_edit or not self.project.slides:
            return
        slide = self.project.slides[self.current_slide_idx]
        slide.unicode_text = self.txt_slide_editor.toPlainText()
        self._dirty = True
        self.live_canvas.set_slide_data(slide, self.project.default_style, self.project.dimensions)

        # Update thumbnail label text without losing editor focus
        item = self.thumb_list.item(self.current_slide_idx)
        if item is not None:
            first_lines = " / ".join(ln.strip() for ln in slide.unicode_text.splitlines()[:2] if ln.strip())
            preview_txt = (first_lines[:34] + "…") if len(first_lines) > 34 else (first_lines or "(Empty slide)")
            marker = " ★" if slide.use_custom_style else ""
            item.setText(f"{self.current_slide_idx + 1}. {preview_txt}{marker}")

        if self._presenting:
            self.presentation_win.update_project(self.project)
        self._sync_remote_state()

    def _on_slides_drag_reordered(self) -> None:
        self._push_undo()
        by_id = {s.id: s for s in self.project.slides}
        new_order: List[SlideItem] = []
        for i in range(self.thumb_list.count()):
            sid = self.thumb_list.item(i).data(Qt.ItemDataRole.UserRole)
            if sid in by_id:
                new_order.append(by_id[sid])
        if len(new_order) == len(self.project.slides):
            self.project.slides = new_order
            self.current_slide_idx = max(0, self.thumb_list.currentRow())
            self._refresh_designer_views()
            self._sync_remote_state()

    def action_add_slide(self) -> None:
        self._push_undo()
        insert_at = self.current_slide_idx + 1 if self.project.slides else 0
        self.project.slides.insert(insert_at, SlideItem(unicode_text=""))
        self.current_slide_idx = insert_at
        self._refresh_designer_views()
        self.txt_slide_editor.setFocus()
        self._sync_remote_state()

    def action_duplicate_slide(self) -> None:
        if not self.project.slides:
            return
        self._push_undo()
        clone = self.project.slides[self.current_slide_idx].clone()
        import uuid
        clone.id = uuid.uuid4().hex[:12]
        self.project.slides.insert(self.current_slide_idx + 1, clone)
        self.current_slide_idx += 1
        self._refresh_designer_views()
        self._sync_remote_state()

    def action_delete_slide(self) -> None:
        if not self.project.slides:
            return
        self._push_undo()
        self.project.slides.pop(self.current_slide_idx)
        self.current_slide_idx = max(0, min(self.current_slide_idx, len(self.project.slides) - 1))
        self._refresh_designer_views()
        self._sync_remote_state()

    def action_move_slide(self, delta: int) -> None:
        if not self.project.slides:
            return
        target = self.current_slide_idx + delta
        if target < 0 or target >= len(self.project.slides):
            return
        self._push_undo()
        self.project.slides[self.current_slide_idx], self.project.slides[target] = (
            self.project.slides[target],
            self.project.slides[self.current_slide_idx],
        )
        self.current_slide_idx = target
        self._refresh_designer_views()
        self._sync_remote_state()

    def action_merge_with_next(self) -> None:
        if len(self.project.slides) < 2 or self.current_slide_idx >= len(self.project.slides) - 1:
            return
        self._push_undo()
        merged = merge_two_slides(
            self.project.slides[self.current_slide_idx],
            self.project.slides[self.current_slide_idx + 1],
        )
        self.project.slides[self.current_slide_idx] = merged
        self.project.slides.pop(self.current_slide_idx + 1)
        self._refresh_designer_views()
        self._sync_remote_state()

    def action_split_current_slide(self) -> None:
        if not self.project.slides:
            return
        self._push_undo()
        s1, s2 = split_single_slide(self.project.slides[self.current_slide_idx])
        self.project.slides[self.current_slide_idx] = s1
        self.project.slides.insert(self.current_slide_idx + 1, s2)
        self._refresh_designer_views()
        self._sync_remote_state()

    # ------------------------------------------------------------------
    # Design Customization Handlers
    # ------------------------------------------------------------------
    def _on_style_changed(self, style: SlideStyle, is_slide_override: bool) -> None:
        self._push_undo()
        if is_slide_override and self.project.slides:
            slide = self.project.slides[self.current_slide_idx]
            slide.use_custom_style = True
            slide.style_override = style.clone()
        else:
            self.project.default_style = style.clone()
            if self.project.slides:
                slide = self.project.slides[self.current_slide_idx]
                slide.use_custom_style = False
                slide.style_override = None

        self._refresh_designer_views()
        if self._presenting:
            self.presentation_win.update_project(self.project)
        self._sync_remote_state()

    def _on_apply_style_to_all(self, style: SlideStyle) -> None:
        self._push_undo()
        self.project.default_style = style.clone()
        for s in self.project.slides:
            s.use_custom_style = False
            s.style_override = None
        self._refresh_designer_views()
        if self._presenting:
            self.presentation_win.update_project(self.project)
        self._sync_remote_state()
        self.statusBar().showMessage("Applied formatting to all slides")

    def _on_dimensions_changed(self, dims: SlideDimensions) -> None:
        self._push_undo()
        self.project.dimensions = dims
        self._load_current_slide_into_center_and_panel()
        if self._presenting:
            self.presentation_win.update_project(self.project)

    # ------------------------------------------------------------------
    # PowerPoint Export
    # ------------------------------------------------------------------
    def action_export_pptx(self, with_backup: bool = False) -> None:
        if not self.project.slides:
            QMessageBox.information(self, "No Slides", "Generate or add at least one slide before exporting to PowerPoint.")
            return

        suggested = f"{self.project.name or 'Tamil_Lyrics'}.pptx"
        out_path, _ = QFileDialog.getSaveFileName(
            self, "Export PowerPoint Presentation", suggested, "PowerPoint Presentation (*.pptx)"
        )
        if not out_path:
            return

        backup_dir = self.project_manager.settings.backup_folder if with_backup else None
        try:
            exported, backup = export_project_to_pptx(self.project, out_path, backup_dir=backup_dir)
        except Exception as exc:
            QMessageBox.critical(self, "Export Failed", f"PowerPoint export failed:\n{exc}")
            return

        msg = f"Exported editable PowerPoint presentation:\n{exported}"
        if backup:
            msg += f"\n\nBackup copy saved:\n{backup}"
        self.statusBar().showMessage(f"Exported {exported.name}")

        box = QMessageBox(self)
        box.setWindowTitle("Export Complete")
        box.setText(msg)
        btn_open_folder = box.addButton("Open Exported Folder", QMessageBox.ButtonRole.ActionRole)
        box.addButton(QMessageBox.StandardButton.Ok)
        box.exec()

        if box.clickedButton() == btn_open_folder:
            self._open_folder(exported.parent)

    @staticmethod
    def _open_folder(folder: Path) -> None:
        try:
            if sys.platform.startswith("win"):
                os.startfile(str(folder))  # type: ignore[attr-defined]
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(folder)])
            else:
                subprocess.Popen(["xdg-open", str(folder)])
        except Exception:
            pass

    # ------------------------------------------------------------------
    # Presentation Mode & Smartphone Remote Control
    # ------------------------------------------------------------------
    def action_start_presentation(self) -> None:
        if not self.project.slides:
            QMessageBox.information(self, "No Slides", "Generate slides first before starting Presentation Mode.")
            return
        self._presenting = True
        self._screen_mode = "normal"
        s = self.project_manager.settings
        self.presentation_win.start_presentation(
            self.project,
            start_index=self.current_slide_idx,
            transitions_enabled=s.presentation_transitions,
            auto_advance_sec=s.presentation_auto_advance_sec,
        )
        self._sync_remote_state()

    def _on_presentation_slide_changed(self, idx: int) -> None:
        self.current_slide_idx = idx
        if 0 <= idx < self.thumb_list.count():
            self.thumb_list.blockSignals(True)
            self.thumb_list.setCurrentRow(idx)
            self.thumb_list.blockSignals(False)
            self._load_current_slide_into_center_and_panel()
        self._sync_remote_state()

    def _on_presentation_screen_mode(self, mode: str) -> None:
        self._screen_mode = mode
        self._sync_remote_state()

    def _on_presentation_closed(self) -> None:
        self._presenting = False
        self._screen_mode = "normal"
        self._sync_remote_state()

    def _build_remote_state(self) -> dict:
        return {
            "project_name": self.project.name,
            "slides": [{"id": s.id, "text": s.unicode_text} for s in self.project.slides],
            "current_index": self.current_slide_idx,
            "presenting": self._presenting,
            "screen_mode": self._screen_mode,
            "bg_color": self.project.default_style.background_color,
            "text_color": self.project.default_style.text_color,
        }

    def _sync_remote_state(self) -> None:
        self.remote_server.broadcast_state(self._build_remote_state())

    def _on_remote_command(self, action: str, payload: dict) -> None:
        if action == "next":
            if self._presenting:
                self.presentation_win.next_slide()
            elif self.project.slides and self.current_slide_idx < len(self.project.slides) - 1:
                self.current_slide_idx += 1
                self._refresh_designer_views()
                self._sync_remote_state()
        elif action == "prev":
            if self._presenting:
                self.presentation_win.prev_slide()
            elif self.project.slides and self.current_slide_idx > 0:
                self.current_slide_idx -= 1
                self._refresh_designer_views()
                self._sync_remote_state()
        elif action == "goto":
            idx = int(payload.get("index", 0))
            if self._presenting:
                self.presentation_win.goto_slide(idx)
            elif self.project.slides:
                self.current_slide_idx = max(0, min(idx, len(self.project.slides) - 1))
                self._refresh_designer_views()
                self._sync_remote_state()
        elif action == "start_presentation":
            self.action_start_presentation()
        elif action == "end_presentation":
            if self._presenting:
                self.presentation_win.end_presentation()
        elif action == "toggle_black":
            if self._presenting:
                self.presentation_win.toggle_black_screen()
            else:
                self._screen_mode = "normal" if self._screen_mode == "black" else "black"
                self._sync_remote_state()
        elif action == "toggle_white":
            if self._presenting:
                self.presentation_win.toggle_white_screen()
            else:
                self._screen_mode = "normal" if self._screen_mode == "white" else "white"
                self._sync_remote_state()
        elif action == "update_slides":
            incoming = payload.get("slides", [])
            if isinstance(incoming, list):
                self._push_undo()
                existing_map = {s.id: s for s in self.project.slides}
                new_slides: List[SlideItem] = []
                for entry in incoming:
                    sid = str(entry.get("id", ""))
                    txt = str(entry.get("text", ""))
                    if sid and sid in existing_map:
                        item = existing_map[sid].clone()
                        item.unicode_text = txt
                    else:
                        item = SlideItem(unicode_text=txt)
                    new_slides.append(item)
                self.project.slides = new_slides
                self.current_slide_idx = max(0, min(self.current_slide_idx, max(0, len(new_slides) - 1)))
                self._refresh_designer_views()
                if self._presenting:
                    self.presentation_win.update_project(self.project)
                self._sync_remote_state()
                self.statusBar().showMessage("Synced lyrics edits from smartphone", 4000)

    def _on_remote_clients_changed(self, ips: List[str]) -> None:
        if ips:
            self.lbl_remote_badge.setText(f"Remote: {len(ips)} phone(s)")
            self.lbl_remote_badge.setStyleSheet("font-size: 11px; color: #059669; font-weight: 700; padding: 6px;")
        elif self.remote_server.is_running:
            self.lbl_remote_badge.setText("Remote: Waiting")
            self.lbl_remote_badge.setStyleSheet("font-size: 11px; color: #2563EB; font-weight: 700; padding: 6px;")
        else:
            self.lbl_remote_badge.setText("Remote: Offline")
            self.lbl_remote_badge.setStyleSheet("font-size: 11px; color: #64748B; padding: 6px;")

    def _on_remote_status_changed(self, running: bool, _msg: str) -> None:
        if running:
            self.lbl_remote_badge.setText("Remote: Waiting")
            self.lbl_remote_badge.setStyleSheet("font-size: 11px; color: #2563EB; font-weight: 700; padding: 6px;")
        else:
            self.lbl_remote_badge.setText("Remote: Offline")
            self.lbl_remote_badge.setStyleSheet("font-size: 11px; color: #64748B; padding: 6px;")

    def _on_settings_saved(self, new_settings: AppSettings) -> None:
        self.project_manager.settings = new_settings
        self.project_manager.save_settings()
        self._apply_theme(new_settings.theme)
        self._configure_autosave()

    # ------------------------------------------------------------------
    # Clean Shutdown
    # ------------------------------------------------------------------
    def closeEvent(self, event) -> None:  # noqa: N802
        if self._dirty:
            self.project_manager.write_autosave(
                self.project, str(self.current_file_path) if self.current_file_path else None
            )
        else:
            self.project_manager.clear_recovery_data()
        self.remote_server.stop()
        if self._presenting:
            self.presentation_win.close()
        super().closeEvent(event)
