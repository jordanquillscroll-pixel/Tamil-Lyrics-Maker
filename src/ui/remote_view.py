"""Phone Remote Control & QR Code Pairing view."""
from __future__ import annotations

from typing import List, Optional

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..remote.network import generate_qr_png_bytes, get_local_ip_addresses
from ..remote.server import RemoteServerBridge


class RemoteView(QWidget):
    """Desktop panel for pairing an Android phone via QR code over Wi-Fi or Windows Hotspot."""

    def __init__(self, server: RemoteServerBridge, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.server = server
        self._adapters: List[tuple[str, str]] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(14)

        lbl_h = QLabel("Smartphone Remote Control & Live Editor")
        lbl_h.setProperty("class", "heading")
        lbl_sub = QLabel(
            "Connect your Android phone over the same Wi-Fi or Windows Mobile Hotspot — no paid app or internet required."
        )
        lbl_sub.setProperty("class", "subheading")
        root.addWidget(lbl_h)
        root.addWidget(lbl_sub)

        body = QHBoxLayout()
        body.setSpacing(18)

        # Left card: QR Code & Pairing Info
        qr_card = QFrame()
        qr_card.setProperty("class", "card")
        qr_lay = QVBoxLayout(qr_card)
        qr_lay.setContentsMargins(20, 20, 20, 20)
        qr_lay.setSpacing(12)
        qr_lay.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)

        self.lbl_qr = QLabel("Start the Remote Server to generate a QR Code")
        self.lbl_qr.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_qr.setFixedSize(260, 260)
        self.lbl_qr.setStyleSheet(
            "background-color: #FFFFFF; color: #475569; border: 1px solid #CBD5E1; border-radius: 12px;"
        )
        qr_lay.addWidget(self.lbl_qr, alignment=Qt.AlignmentFlag.AlignCenter)

        self.lbl_url = QLabel("Server Offline")
        self.lbl_url.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.lbl_url.setStyleSheet("font-family: Consolas, monospace; font-size: 13px; font-weight: 700;")
        self.lbl_url.setAlignment(Qt.AlignmentFlag.AlignCenter)
        qr_lay.addWidget(self.lbl_url)

        self.lbl_pin = QLabel("Pairing PIN: ------")
        self.lbl_pin.setStyleSheet("font-size: 18px; font-weight: 800; letter-spacing: 3px; color: #2563EB;")
        self.lbl_pin.setAlignment(Qt.AlignmentFlag.AlignCenter)
        qr_lay.addWidget(self.lbl_pin)

        btn_row = QHBoxLayout()
        self.btn_toggle = QPushButton("Start Remote Server")
        self.btn_toggle.setProperty("class", "primary")
        self.btn_toggle.setMinimumHeight(38)
        self.btn_toggle.clicked.connect(self._toggle_server)

        self.btn_regen = QPushButton("New PIN / QR")
        self.btn_regen.setMinimumHeight(38)
        self.btn_regen.clicked.connect(self._regenerate_pin)
        btn_row.addWidget(self.btn_toggle, 1)
        btn_row.addWidget(self.btn_regen)
        qr_lay.addLayout(btn_row)

        body.addWidget(qr_card, 1)

        # Right card: Network selector, Connected Devices, Instructions
        info_card = QFrame()
        info_card.setProperty("class", "card")
        info_lay = QVBoxLayout(info_card)
        info_lay.setContentsMargins(18, 18, 18, 18)
        info_lay.setSpacing(12)

        net_row = QHBoxLayout()
        net_row.addWidget(QLabel("Network Interface:"))
        self.cmb_adapter = QComboBox()
        self.cmb_adapter.currentIndexChanged.connect(self._refresh_qr)
        btn_refresh = QPushButton("Refresh")
        btn_refresh.clicked.connect(self._refresh_adapters)
        net_row.addWidget(self.cmb_adapter, 1)
        net_row.addWidget(btn_refresh)
        info_lay.addLayout(net_row)

        self.lbl_status = QLabel("Status: Stopped (Desktop works normally offline)")
        self.lbl_status.setStyleSheet("font-weight: 700;")
        info_lay.addWidget(self.lbl_status)

        info_lay.addWidget(QLabel("Connected Smartphones:"))
        self.lst_clients = QListWidget()
        self.lst_clients.setMaximumHeight(110)
        info_lay.addWidget(self.lst_clients)

        steps = QLabel(
            "<b>How to Connect (Wi-Fi or Windows Mobile Hotspot):</b><br><br>"
            "1. Connect your PC and Android phone to the same Wi-Fi network, "
            "or enable <b>Windows Mobile Hotspot</b> and connect your phone to it.<br>"
            "2. Click <b>Start Remote Server</b>.<br>"
            "3. Scan the QR code with your phone camera (opens directly in Chrome/Browser).<br>"
            "4. Control slides (Next, Previous, Jump, Start/End, Black/White Screen) "
            "or switch to the <b>Edit Lyrics</b> tab on your phone to edit & sync live."
        )
        steps.setWordWrap(True)
        info_lay.addWidget(steps)
        info_lay.addStretch(1)

        body.addWidget(info_card, 1)
        root.addLayout(body, 1)

        self.server.clients_changed.connect(self._on_clients_changed)
        self.server.server_status_changed.connect(self._on_server_status)
        self._refresh_adapters()

    def _refresh_adapters(self) -> None:
        self._adapters = get_local_ip_addresses()
        self.cmb_adapter.blockSignals(True)
        self.cmb_adapter.clear()
        for label, _ in self._adapters:
            self.cmb_adapter.addItem(label)
        self.cmb_adapter.blockSignals(False)
        self._refresh_qr()

    def _selected_ip(self) -> str:
        idx = self.cmb_adapter.currentIndex()
        if 0 <= idx < len(self._adapters):
            return self._adapters[idx][1]
        return "127.0.0.1"

    def _toggle_server(self) -> None:
        if self.server.is_running:
            self.server.stop()
        else:
            self.server.start()
            self._refresh_qr()

    def _regenerate_pin(self) -> None:
        self.server.regenerate_credentials()
        self._refresh_qr()

    def _refresh_qr(self) -> None:
        if not self.server.is_running:
            self.lbl_qr.setPixmap(QPixmap())
            self.lbl_qr.setText("Start the Remote Server to generate a QR Code")
            self.lbl_url.setText("Server Offline")
            self.lbl_pin.setText("Pairing PIN: ------")
            return

        ip = self._selected_ip()
        url = self.server.build_pairing_url(ip)
        png_bytes = generate_qr_png_bytes(url, box_size=7, border=2)
        pix = QPixmap()
        pix.loadFromData(png_bytes, "PNG")
        self.lbl_qr.setPixmap(
            pix.scaled(248, 248, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        )
        self.lbl_url.setText(f"http://{ip}:{self.server.port}")
        self.lbl_pin.setText(f"Pairing PIN: {self.server.pin}")

    def _on_server_status(self, running: bool, msg: str) -> None:
        if running:
            self.btn_toggle.setText("Stop Remote Server")
            self.btn_toggle.setProperty("class", "danger")
            self.lbl_status.setText(f"Status: Active ({msg})")
            self.lbl_status.setStyleSheet("font-weight: 700; color: #059669;")
        else:
            self.btn_toggle.setText("Start Remote Server")
            self.btn_toggle.setProperty("class", "primary")
            self.lbl_status.setText(f"Status: {msg}")
            self.lbl_status.setStyleSheet("font-weight: 700; color: #64748B;")
        self.btn_toggle.style().unpolish(self.btn_toggle)
        self.btn_toggle.style().polish(self.btn_toggle)
        self._refresh_qr()

    def _on_clients_changed(self, ips: List[str]) -> None:
        self.lst_clients.clear()
        if not ips:
            self.lst_clients.addItem("No phone connected")
        else:
            for ip in ips:
                self.lst_clients.addItem(f"Connected Phone: {ip}")
