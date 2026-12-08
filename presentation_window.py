"""Full-screen projector presentation window with keyboard, timer, and phone remote support."""
from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QKeyEvent, QMouseEvent
from PySide6.QtWidgets import QVBoxLayout, QWidget

from ..core.models import ProjectData
from .slide_canvas import SlideCanvas


class PresentationWindow(QWidget):
    """Frameless full-screen lyric presentation window for projectors."""

    slide_changed = Signal(int)
    presentation_closed = Signal()
    screen_mode_changed = Signal(str)

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent, Qt.WindowType.Window)
        self.setWindowTitle("Tamil Lyrics Presentation")
        self.setStyleSheet("background-color: #000000;")
        self.setCursor(Qt.CursorShape.BlankCursor)

        self._project: Optional[ProjectData] = None
        self._current_index: int = 0
        self._screen_mode: str = "normal"  # "normal" | "black" | "white"
        self._transitions_enabled: bool = True
        self._fade_step: float = 1.0

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.canvas = SlideCanvas(self, draw_border=False)
        layout.addWidget(self.canvas)

        # Optional smooth fade-in timer (disabled cleanly when transitions_enabled=False)
        self._fade_timer = QTimer(self)
        self._fade_timer.setInterval(18)
        self._fade_timer.timeout.connect(self._on_fade_tick)

        # Optional auto-advance timer
        self._auto_timer = QTimer(self)
        self._auto_timer.timeout.connect(self.next_slide)

    def start_presentation(
        self,
        project: ProjectData,
        start_index: int = 0,
        transitions_enabled: bool = True,
        auto_advance_sec: int = 0,
    ) -> None:
        self._project = project
        self._transitions_enabled = transitions_enabled
        self._screen_mode = "normal"
        self._current_index = max(0, min(start_index, max(0, len(project.slides) - 1)))
        self._render_current(animate=False)

        if auto_advance_sec and auto_advance_sec > 0:
            self._auto_timer.start(int(auto_advance_sec) * 1000)
        else:
            self._auto_timer.stop()

        self.showFullScreen()
        self.raise_()
        self.activateWindow()

    def update_project(self, project: ProjectData, keep_index: bool = True) -> None:
        self._project = project
        if not keep_index or self._current_index >= len(project.slides):
            self._current_index = max(0, min(self._current_index, max(0, len(project.slides) - 1)))
        self._render_current(animate=False)

    def _render_current(self, animate: bool = True) -> None:
        if not self._project or not self._project.slides:
            self.canvas.set_slide_data(None, self._project.default_style if self._project else None, self._project.dimensions if self._project else None, self._screen_mode)
            return
        slide = self._project.slides[self._current_index]
        self.canvas.set_slide_data(slide, self._project.default_style, self._project.dimensions, self._screen_mode)
        if animate and self._transitions_enabled and self._screen_mode == "normal":
            self._fade_step = 0.25
            self.canvas.set_content_opacity(self._fade_step)
            self._fade_timer.start()
        else:
            self._fade_timer.stop()
            self.canvas.set_content_opacity(1.0)

    def _on_fade_tick(self) -> None:
        self._fade_step = min(1.0, self._fade_step + 0.15)
        self.canvas.set_content_opacity(self._fade_step)
        if self._fade_step >= 1.0:
            self._fade_timer.stop()

    def next_slide(self) -> None:
        if not self._project or not self._project.slides:
            return
        if self._current_index < len(self._project.slides) - 1:
            self._current_index += 1
            self._screen_mode = "normal"
            self._render_current(animate=True)
            self.slide_changed.emit(self._current_index)

    def prev_slide(self) -> None:
        if not self._project or not self._project.slides:
            return
        if self._current_index > 0:
            self._current_index -= 1
            self._screen_mode = "normal"
            self._render_current(animate=True)
            self.slide_changed.emit(self._current_index)

    def goto_slide(self, index: int) -> None:
        if not self._project or not self._project.slides:
            return
        clamped = max(0, min(index, len(self._project.slides) - 1))
        self._current_index = clamped
        self._screen_mode = "normal"
        self._render_current(animate=True)
        self.slide_changed.emit(self._current_index)

    def toggle_black_screen(self) -> None:
        self._screen_mode = "normal" if self._screen_mode == "black" else "black"
        self.canvas.set_screen_mode(self._screen_mode)
        self.screen_mode_changed.emit(self._screen_mode)

    def toggle_white_screen(self) -> None:
        self._screen_mode = "normal" if self._screen_mode == "white" else "white"
        self.canvas.set_screen_mode(self._screen_mode)
        self.screen_mode_changed.emit(self._screen_mode)

    def end_presentation(self) -> None:
        self._auto_timer.stop()
        self._fade_timer.stop()
        self.close()

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        key = event.key()
        if key in (Qt.Key.Key_Space, Qt.Key.Key_Right, Qt.Key.Key_Down, Qt.Key.Key_PageDown):
            self.next_slide()
        elif key in (Qt.Key.Key_Left, Qt.Key.Key_Up, Qt.Key.Key_PageUp, Qt.Key.Key_Backspace):
            self.prev_slide()
        elif key == Qt.Key.Key_B:
            self.toggle_black_screen()
        elif key == Qt.Key.Key_W:
            self.toggle_white_screen()
        elif key == Qt.Key.Key_Escape:
            self.end_presentation()
        else:
            super().keyPressEvent(event)

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.next_slide()
        elif event.button() == Qt.MouseButton.RightButton:
            self.prev_slide()

    def closeEvent(self, event) -> None:  # noqa: N802
        self._auto_timer.stop()
        self._fade_timer.stop()
        self.presentation_closed.emit()
        super().closeEvent(event)
