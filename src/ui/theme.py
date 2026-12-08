"""Modern Light and Dark QSS themes for Windows 10/11 desktop presentation."""
from __future__ import annotations

LIGHT_THEME_QSS = """
QMainWindow, QWidget {
    background-color: #F8FAFC;
    color: #0F172A;
    font-family: "Segoe UI", "Noto Sans Tamil", "Nirmala UI", sans-serif;
    font-size: 13px;
}
QFrame#NavSidebar {
    background-color: #FFFFFF;
    border-right: 1px solid #E2E8F0;
}
QPushButton.navBtn {
    text-align: left;
    padding: 10px 14px;
    border: none;
    border-radius: 8px;
    background: transparent;
    color: #334155;
    font-weight: 600;
    font-size: 13px;
}
QPushButton.navBtn:hover {
    background-color: #F1F5F9;
    color: #0F172A;
}
QPushButton.navBtn[active="true"] {
    background-color: #EFF6FF;
    color: #1D4ED8;
}
QFrame.card {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
}
QPushButton {
    background-color: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 7px;
    padding: 7px 13px;
    color: #0F172A;
    font-weight: 600;
}
QPushButton:hover {
    background-color: #F1F5F9;
    border-color: #94A3B8;
}
QPushButton:pressed {
    background-color: #E2E8F0;
}
QPushButton:disabled {
    color: #94A3B8;
    background-color: #F8FAFC;
}
QPushButton.primary {
    background-color: #2563EB;
    border: 1px solid #1D4ED8;
    color: #FFFFFF;
}
QPushButton.primary:hover {
    background-color: #1D4ED8;
}
QPushButton.success {
    background-color: #059669;
    border: 1px solid #047857;
    color: #FFFFFF;
}
QPushButton.success:hover {
    background-color: #047857;
}
QPushButton.danger {
    background-color: #DC2626;
    border: 1px solid #B91C1C;
    color: #FFFFFF;
}
QPushButton.danger:hover {
    background-color: #B91C1C;
}
QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox, QComboBox {
    background-color: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 7px;
    padding: 6px 8px;
    color: #0F172A;
    selection-background-color: #BFDBFE;
}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QComboBox:focus {
    border: 1px solid #2563EB;
}
QListWidget {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 8px;
    outline: none;
}
QListWidget::item {
    padding: 8px;
    border-radius: 6px;
    margin: 2px 4px;
}
QListWidget::item:selected {
    background-color: #DBEAFE;
    color: #1E3A8A;
}
QGroupBox {
    font-weight: 700;
    border: 1px solid #E2E8F0;
    border-radius: 8px;
    margin-top: 10px;
    padding-top: 12px;
    background-color: #FFFFFF;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 4px;
    color: #334155;
}
QToolBar {
    background-color: #FFFFFF;
    border-bottom: 1px solid #E2E8F0;
    spacing: 6px;
    padding: 4px 8px;
}
QStatusBar {
    background-color: #FFFFFF;
    border-top: 1px solid #E2E8F0;
    color: #475569;
}
QLabel.heading {
    font-size: 20px;
    font-weight: 700;
    color: #0F172A;
}
QLabel.subheading {
    font-size: 13px;
    color: #64748B;
}
"""

DARK_THEME_QSS = """
QMainWindow, QWidget {
    background-color: #0F172A;
    color: #F1F5F9;
    font-family: "Segoe UI", "Noto Sans Tamil", "Nirmala UI", sans-serif;
    font-size: 13px;
}
QFrame#NavSidebar {
    background-color: #1E293B;
    border-right: 1px solid #334155;
}
QPushButton.navBtn {
    text-align: left;
    padding: 10px 14px;
    border: none;
    border-radius: 8px;
    background: transparent;
    color: #CBD5E1;
    font-weight: 600;
    font-size: 13px;
}
QPushButton.navBtn:hover {
    background-color: #334155;
    color: #FFFFFF;
}
QPushButton.navBtn[active="true"] {
    background-color: #1D4ED8;
    color: #FFFFFF;
}
QFrame.card {
    background-color: #1E293B;
    border: 1px solid #334155;
    border-radius: 10px;
}
QPushButton {
    background-color: #1E293B;
    border: 1px solid #475569;
    border-radius: 7px;
    padding: 7px 13px;
    color: #F1F5F9;
    font-weight: 600;
}
QPushButton:hover {
    background-color: #334155;
    border-color: #64748B;
}
QPushButton:pressed {
    background-color: #475569;
}
QPushButton:disabled {
    color: #64748B;
    background-color: #0F172A;
}
QPushButton.primary {
    background-color: #3B82F6;
    border: 1px solid #2563EB;
    color: #FFFFFF;
}
QPushButton.primary:hover {
    background-color: #2563EB;
}
QPushButton.success {
    background-color: #10B981;
    border: 1px solid #059669;
    color: #052E16;
}
QPushButton.danger {
    background-color: #EF4444;
    border: 1px solid #DC2626;
    color: #FFFFFF;
}
QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox, QComboBox {
    background-color: #0F172A;
    border: 1px solid #475569;
    border-radius: 7px;
    padding: 6px 8px;
    color: #F8FAFC;
    selection-background-color: #1D4ED8;
}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QComboBox:focus {
    border: 1px solid #3B82F6;
}
QListWidget {
    background-color: #1E293B;
    border: 1px solid #334155;
    border-radius: 8px;
    outline: none;
}
QListWidget::item {
    padding: 8px;
    border-radius: 6px;
    margin: 2px 4px;
}
QListWidget::item:selected {
    background-color: #1D4ED8;
    color: #FFFFFF;
}
QGroupBox {
    font-weight: 700;
    border: 1px solid #334155;
    border-radius: 8px;
    margin-top: 10px;
    padding-top: 12px;
    background-color: #1E293B;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 4px;
    color: #CBD5E1;
}
QToolBar {
    background-color: #1E293B;
    border-bottom: 1px solid #334155;
    spacing: 6px;
    padding: 4px 8px;
}
QStatusBar {
    background-color: #1E293B;
    border-top: 1px solid #334155;
    color: #94A3B8;
}
QLabel.heading {
    font-size: 20px;
    font-weight: 700;
    color: #F8FAFC;
}
QLabel.subheading {
    font-size: 13px;
    color: #94A3B8;
}
"""


def get_theme_qss(theme_name: str) -> str:
    return DARK_THEME_QSS if (theme_name or "").lower() == "dark" else LIGHT_THEME_QSS
