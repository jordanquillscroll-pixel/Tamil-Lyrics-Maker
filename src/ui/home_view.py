"""Clean Home screen with quick actions and recent projects list."""
from __future__ import annotations

from pathlib import Path
from typing import List, Optional

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class HomeView(QWidget):
    """Landing dashboard for creating, opening, and resuming Tamil song projects."""

    new_song_requested = Signal()
    open_project_requested = Signal()
    import_txt_requested = Signal()
    import_pptx_requested = Signal()
    open_recent_requested = Signal(str)
    open_remote_requested = Signal()

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(18)

        lbl_h = QLabel("Tamil Lyrics PPT Maker")
        lbl_h.setProperty("class", "heading")
        lbl_sub = QLabel(
            "Convert Tamil song lyrics into clean, editable PowerPoint slides for church Mass, worship, and choir presentations."
        )
        lbl_sub.setProperty("class", "subheading")
        lbl_sub.setWordWrap(True)
        root.addWidget(lbl_h)
        root.addWidget(lbl_sub)

        # Quick Action Cards
        actions_row = QHBoxLayout()
        actions_row.setSpacing(12)

        btn_new = QPushButton("New Song Project")
        btn_new.setProperty("class", "primary")
        btn_new.setMinimumHeight(48)
        btn_new.clicked.connect(self.new_song_requested.emit)

        btn_open = QPushButton("Open Project (.tlppt)")
        btn_open.setMinimumHeight(48)
        btn_open.clicked.connect(self.open_project_requested.emit)

        btn_pptx = QPushButton("Import PPTX (.pptx)")
        btn_pptx.setMinimumHeight(48)
        btn_pptx.clicked.connect(self.import_pptx_requested.emit)

        btn_txt = QPushButton("Import Lyrics (.TXT)")
        btn_txt.setMinimumHeight(48)
        btn_txt.clicked.connect(self.import_txt_requested.emit)

        btn_remote = QPushButton("Connect Phone Remote")
        btn_remote.setMinimumHeight(48)
        btn_remote.clicked.connect(self.open_remote_requested.emit)

        for b in (btn_new, btn_open, btn_pptx, btn_txt, btn_remote):
            actions_row.addWidget(b, 1)
        root.addLayout(actions_row)

        # Recent Projects Card
        rec_card = QFrame()
        rec_card.setProperty("class", "card")
        rec_lay = QVBoxLayout(rec_card)
        rec_lay.setContentsMargins(16, 14, 16, 14)
        rec_lay.setSpacing(8)

        lbl_rec = QLabel("Recent Projects")
        lbl_rec.setStyleSheet("font-size: 15px; font-weight: 700;")
        rec_lay.addWidget(lbl_rec)

        self.lst_recent = QListWidget()
        self.lst_recent.itemDoubleClicked.connect(self._on_recent_clicked)
        rec_lay.addWidget(self.lst_recent, 1)

        root.addWidget(rec_card, 1)

    def set_recent_projects(self, paths: List[str]) -> None:
        self.lst_recent.clear()
        if not paths:
            item = QListWidgetItem("No recent projects yet. Click 'New Song Project' to begin.")
            item.setData(100, "")
            self.lst_recent.addItem(item)
            return
        for p in paths:
            path_obj = Path(p)
            item = QListWidgetItem(f"{path_obj.stem}   —   {path_obj}")
            item.setData(100, str(path_obj))
            self.lst_recent.addItem(item)

    def _on_recent_clicked(self, item: QListWidgetItem) -> None:
        path = item.data(100)
        if path:
            self.open_recent_requested.emit(path)
