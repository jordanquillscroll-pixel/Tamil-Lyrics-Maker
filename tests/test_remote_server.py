"""Tests for Phone Remote Control HTTP pairing, WebSocket commands, and QR code."""
import time
from fastapi.testclient import TestClient
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from src.remote.network import generate_qr_png_bytes, get_local_ip_addresses
from src.remote.server import RemoteServerBridge


def test_qr_and_network_discovery():
    adapters = get_local_ip_addresses()
    assert len(adapters) >= 1
    png = generate_qr_png_bytes("http://192.168.137.1:8765/?token=abc123")
    assert png.startswith(b"\x89PNG")
    assert len(png) > 200


def test_remote_pairing_and_websocket_sync():
    app = QApplication.instance() or QApplication([])
    bridge = RemoteServerBridge()
    bridge.broadcast_state({
        "project_name": "Mass Hymn",
        "slides": [{"id": "s1", "text": "ஆண்டவரே"}, {"id": "s2", "text": "அல்லேலூயா"}],
        "current_index": 0,
        "presenting": False,
        "screen_mode": "normal",
        "bg_color": "#000000",
        "text_color": "#ffffff",
    })

    received = []
    bridge.command_received.connect(
        lambda action, payload: received.append((action, payload)),
        Qt.ConnectionType.QueuedConnection,
    )

    client = TestClient(bridge.app)

    # Mobile UI served cleanly offline
    r_home = client.get("/")
    assert r_home.status_code == 200
    assert "Tamil Lyrics Remote" in r_home.text

    # Wrong PIN rejected
    r_bad = client.post("/api/pair", json={"pin": "000000"})
    assert r_bad.status_code == 401

    # Correct PIN yields session token
    r_ok = client.post("/api/pair", json={"pin": bridge.pin})
    assert r_ok.status_code == 200
    token = r_ok.json()["token"]
    assert token == bridge.session_token

    # Valid WebSocket receives initial state_sync and forwards control + mobile edit commands
    with client.websocket_connect(f"/ws?token={token}") as ws:
        init_msg = ws.receive_json()
        assert init_msg["type"] == "state_sync"
        assert init_msg["state"]["project_name"] == "Mass Hymn"

        ws.send_json({"action": "next"})
        ws.send_json({"action": "toggle_black"})
        ws.send_json({
            "action": "update_slides",
            "slides": [{"id": "s1", "text": "திருத்தப்பட்ட பாடல்"}],
        })
        time.sleep(0.05)

    # Pump Qt event loop to deliver cross-thread queued signals
    for _ in range(10):
        app.processEvents()
        time.sleep(0.01)

    actions = [a for a, _ in received]
    assert "next" in actions
    assert "toggle_black" in actions
    assert "update_slides" in actions
