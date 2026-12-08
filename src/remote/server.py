"""Local FastAPI + WebSocket server for smartphone remote control and live lyrics editing."""
from __future__ import annotations

import asyncio
import secrets
import threading
from typing import Any, Dict, List, Optional, Set

import uvicorn
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from PySide6.QtCore import QObject, Signal

from .mobile_ui import MOBILE_REMOTE_HTML
from .network import find_free_port


class PairRequest(BaseModel):
    pin: str


class RemoteServerBridge(QObject):
    """Thread-safe bridge between the background HTTP/WebSocket server and Qt UI."""

    command_received = Signal(str, dict)  # (action, payload)
    clients_changed = Signal(list)  # list of connected client IP strings
    server_status_changed = Signal(bool, str)  # (running, message)

    def __init__(self) -> None:
        super().__init__()
        self.pin: str = f"{secrets.randbelow(900000) + 100000}"
        self.session_token: str = secrets.token_urlsafe(16)
        self.port: int = 8765
        self._running: bool = False
        self._thread: Optional[threading.Thread] = None
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._uvicorn_server: Optional[uvicorn.Server] = None
        self._clients: Set[WebSocket] = set()
        self._client_ips: Dict[WebSocket, str] = {}
        self._state_lock = threading.Lock()
        self._latest_state: Dict[str, Any] = {
            "project_name": "Untitled Song",
            "slides": [],
            "current_index": 0,
            "presenting": False,
            "screen_mode": "normal",
            "bg_color": "#000000",
            "text_color": "#ffffff",
        }
        self.app = self._build_app()

    def _build_app(self) -> FastAPI:
        app = FastAPI(title="Tamil Lyrics PPT Maker Remote", docs_url=None, redoc_url=None)
        bridge = self

        @app.get("/", response_class=HTMLResponse)
        async def index() -> str:
            return MOBILE_REMOTE_HTML

        @app.get("/api/health")
        async def health() -> Dict[str, Any]:
            return {"status": "ok", "clients": len(bridge._clients)}

        @app.post("/api/pair")
        async def pair(req: PairRequest) -> Dict[str, str]:
            if secrets.compare_digest(req.pin.strip(), bridge.pin):
                return {"token": bridge.session_token}
            raise HTTPException(status_code=401, detail="Incorrect pairing PIN.")

        @app.websocket("/ws")
        async def websocket_endpoint(ws: WebSocket, token: str = "") -> None:
            if not token or not secrets.compare_digest(token, bridge.session_token):
                await ws.close(code=4001)
                return

            await ws.accept()
            client_ip = ws.client.host if ws.client else "unknown"
            bridge._clients.add(ws)
            bridge._client_ips[ws] = client_ip
            bridge.clients_changed.emit(list(bridge._client_ips.values()))

            try:
                with bridge._state_lock:
                    initial_state = dict(bridge._latest_state)
                await ws.send_json({"type": "state_sync", "state": initial_state})

                while True:
                    data = await ws.receive_json()
                    action = str(data.get("action", "")).strip()
                    if action:
                        bridge.command_received.emit(action, data)
            except WebSocketDisconnect:
                pass
            except Exception:
                pass
            finally:
                bridge._clients.discard(ws)
                bridge._client_ips.pop(ws, None)
                bridge.clients_changed.emit(list(bridge._client_ips.values()))

        return app

    @property
    def is_running(self) -> bool:
        return self._running

    def regenerate_credentials(self) -> None:
        self.pin = f"{secrets.randbelow(900000) + 100000}"
        self.session_token = secrets.token_urlsafe(16)

    def build_pairing_url(self, host_ip: str) -> str:
        return f"http://{host_ip}:{self.port}/?token={self.session_token}"

    def start(self, preferred_port: int = 8765) -> int:
        if self._running:
            return self.port
        self.port = find_free_port(preferred_port)
        self._running = True
        self._thread = threading.Thread(target=self._run_server, daemon=True)
        self._thread.start()
        self.server_status_changed.emit(True, f"Listening on port {self.port}")
        return self.port

    def _run_server(self) -> None:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        self._loop = loop
        config = uvicorn.Config(
            self.app,
            host="0.0.0.0",
            port=self.port,
            log_config=None,
            access_log=False,
            loop="asyncio",
            http="h11",
            ws="websockets",
        )
        server = uvicorn.Server(config)
        self._uvicorn_server = server
        try:
            loop.run_until_complete(server.serve())
        except Exception as exc:
            self.server_status_changed.emit(False, f"Server error: {exc}")
        finally:
            self._running = False
            self._clients.clear()
            self._client_ips.clear()
            self.clients_changed.emit([])
            self.server_status_changed.emit(False, "Server stopped")

    def stop(self) -> None:
        if self._uvicorn_server is not None:
            self._uvicorn_server.should_exit = True
        self._running = False

    def broadcast_state(self, state: Dict[str, Any]) -> None:
        """Update cached state and push to all connected WebSocket clients."""
        with self._state_lock:
            self._latest_state = dict(state)
        if not self._running or self._loop is None or not self._clients:
            return

        async def _send_all() -> None:
            dead: List[WebSocket] = []
            payload = {"type": "state_sync", "state": state}
            for ws in list(self._clients):
                try:
                    await ws.send_json(payload)
                except Exception:
                    dead.append(ws)
            for ws in dead:
                self._clients.discard(ws)
                self._client_ips.pop(ws, None)

        try:
            asyncio.run_coroutine_threadsafe(_send_all(), self._loop)
        except Exception:
            pass
