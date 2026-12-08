"""Entry point for Tamil Lyrics PPT Maker Windows Desktop Application."""
from __future__ import annotations

import os
import sys
import traceback

# In PyInstaller windowed mode (console=False), sys.stdout and sys.stderr are None.
# Guard them so libraries like uvicorn/logging never fail with NoneType errors.
if sys.stdout is None:
    sys.stdout = open(os.devnull, "w", encoding="utf-8")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w", encoding="utf-8")

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QMessageBox

from src import APP_NAME
from src.ui.main_window import MainWindow


def main() -> int:
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName("TamilLyricsPPTMaker")

    def _excepthook(exc_type, exc_value, exc_tb):
        details = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
        QMessageBox.critical(
            None,
            f"{APP_NAME} — Unexpected Error",
            f"An unexpected error occurred:\n\n{exc_value}\n\nDetails:\n{details[:1200]}",
        )

    sys.excepthook = _excepthook

    window = MainWindow()
    window.show()
    window.check_crash_recovery()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
