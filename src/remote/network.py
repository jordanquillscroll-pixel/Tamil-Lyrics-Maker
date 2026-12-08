"""Local LAN / Windows Mobile Hotspot IP detection and QR code generation."""
from __future__ import annotations

import io
import socket
from typing import List, Tuple

import qrcode
from PIL import Image


def get_local_ip_addresses() -> List[Tuple[str, str]]:
    """Return list of (label, ipv4) tuples suitable for LAN Wi-Fi and Windows Mobile Hotspot.

    Prioritizes primary outbound LAN IP and Windows Mobile Hotspot (192.168.137.1).
    """
    candidates: List[str] = []

    # 1. Primary outbound interface IP (no actual packet sent for UDP connect)
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.settimeout(0.5)
        sock.connect(("8.8.8.8", 80))
        primary_ip = sock.getsockname()[0]
        sock.close()
        if primary_ip and not primary_ip.startswith("127."):
            candidates.append(primary_ip)
    except Exception:
        pass

    # 2. All host interface IPs (catches Windows Mobile Hotspot 192.168.137.1, Wi-Fi, Ethernet)
    try:
        hostname = socket.gethostname()
        _, _, ip_list = socket.gethostbyname_ex(hostname)
        for ip in ip_list:
            if ip and not ip.startswith("127.") and ip not in candidates:
                candidates.append(ip)
    except Exception:
        pass

    if not candidates:
        candidates.append("127.0.0.1")

    labeled: List[Tuple[str, str]] = []
    for ip in candidates:
        if ip == "192.168.137.1":
            label = f"Windows Mobile Hotspot ({ip})"
        elif ip.startswith("192.168.") or ip.startswith("10.") or ip.startswith("172."):
            label = f"Local Wi-Fi / LAN ({ip})"
        elif ip == "127.0.0.1":
            label = f"Localhost Only ({ip})"
        else:
            label = f"Network Adapter ({ip})"
        labeled.append((label, ip))

    return labeled


def find_free_port(preferred_port: int = 8765) -> int:
    """Return preferred_port if available, otherwise an available ephemeral port."""
    for port in (preferred_port, preferred_port + 1, preferred_port + 2, 0):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                s.bind(("0.0.0.0", port))
                return s.getsockname()[1]
        except OSError:
            continue
    return 8765


def generate_qr_png_bytes(url: str, box_size: int = 8, border: int = 2) -> bytes:
    """Generate a high-contrast PNG QR code for the given URL."""
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=box_size,
        border=border,
    )
    qr.add_data(url)
    qr.make(fit=True)
    img: Image.Image = qr.make_image(fill_color="#111827", back_color="#FFFFFF").convert("RGB")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
