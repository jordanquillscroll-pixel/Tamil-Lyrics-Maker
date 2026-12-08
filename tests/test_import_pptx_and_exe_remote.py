"""Tests for importing existing PPTX files and headless windowed remote server startup."""
import sys
import time
from pathlib import Path

import httpx

from src.core.models import ProjectData, SlideDimensions, SlideItem, SlideStyle
from src.core.pptx_exporter import export_project_to_pptx
from src.core.pptx_importer import import_pptx_to_project
from src.remote.server import RemoteServerBridge


def test_import_existing_pptx_roundtrip(tmp_path: Path):
    orig = ProjectData(
        name="Choir Hymn",
        dimensions=SlideDimensions.standard_4_3(),
        default_style=SlideStyle(
            background_color="#112233",
            text_color="#FFEE00",
            font_family="Noto Sans Tamil",
            font_size=40,
            bold=True,
            alignment="center",
        ),
        slides=[
            SlideItem(unicode_text="ஆண்டவரே என் ஆயன்\nஎனக்குக் குறைவு ஏதுமில்லை"),
            SlideItem(unicode_text="தூய ஆவியானவரே"),
        ],
    )
    pptx_file = tmp_path / "choir.pptx"
    export_project_to_pptx(orig, pptx_file)

    imported = import_pptx_to_project(pptx_file)
    assert imported.name == "choir"
    assert imported.dimensions.preset == "4:3"
    assert len(imported.slides) == 2
    assert "ஆண்டவரே என் ஆயன்" in imported.slides[0].unicode_text
    assert "தூய ஆவியானவரே" in imported.slides[1].unicode_text
    assert imported.default_style.background_color == "#112233"
    assert imported.default_style.text_color == "#FFEE00"


def test_remote_server_starts_with_none_stdout_stderr():
    old_out, old_err = sys.stdout, sys.stderr
    sys.stdout = None
    sys.stderr = None
    bridge = RemoteServerBridge()
    try:
        port = bridge.start(preferred_port=0)
        # Wait briefly for uvicorn background thread to bind
        ok = False
        for _ in range(20):
            try:
                r = httpx.get(f"http://127.0.0.1:{port}/api/health", timeout=0.5)
                if r.status_code == 200:
                    ok = True
                    break
            except Exception:
                time.sleep(0.1)
        assert ok, "Remote server did not respond when stdout/stderr were None"
    finally:
        bridge.stop()
        sys.stdout, sys.stderr = old_out, old_err
