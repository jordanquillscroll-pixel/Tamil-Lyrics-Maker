"""Tests for strict lyric-only editable PPTX export (Unicode & Bamini) + LibreOffice check."""
import shutil
import subprocess
from pathlib import Path

from pptx import Presentation

from src.core.models import ProjectData, SlideDimensions, SlideItem, SlideStyle
from src.core.pptx_exporter import export_project_to_pptx
from src.core.tamil_converter import find_unconverted_tamil_chars, unicode_to_bamini


def test_strict_lyric_only_unicode_and_bamini_pptx(tmp_path: Path):
    proj = ProjectData(
        name="Worship Song Test",
        dimensions=SlideDimensions.widescreen_16_9(),
        default_style=SlideStyle(
            background_mode="solid",
            background_color="#000000",
            text_color="#FFFFFF",
            font_family="Noto Sans Tamil",
            font_size=44,
            bold=True,
            alignment="center",
            vertical_alignment="middle",
            encoding="unicode",
        ),
        slides=[
            SlideItem(unicode_text="ஆண்டவரே என் ஆயன்\nஎனக்குக் குறைவு ஏதுமில்லை\n[NEW SLIDE]"),
            SlideItem(unicode_text="தூய ஆவியானவரே\nபூமியெங்கும் உம் புகழ்"),
        ],
    )

    out_uni = tmp_path / "unicode_song.pptx"
    backup_dir = tmp_path / "backups"
    exported, backup = export_project_to_pptx(proj, out_uni, backup_dir=backup_dir)
    assert exported.exists()
    assert backup is not None and backup.exists()

    prs = Presentation(str(exported))
    assert len(prs.slides) == 2
    assert round(prs.slide_width.inches, 2) == 13.33
    assert round(prs.slide_height.inches, 2) == 7.50

    for slide in prs.slides:
        # STRICT LYRIC-ONLY: exactly 1 editable text box, zero titles/footers/numbers/logos
        assert len(slide.shapes) == 1
        shape = slide.shapes[0]
        assert shape.has_text_frame
        text = shape.text_frame.text
        assert "[NEW SLIDE]" not in text
        assert "Worship Song Test" not in text

    assert "ஆண்டவரே என் ஆயன்" in prs.slides[0].shapes[0].text_frame.text

    # Test Bamini export mode (preserves original Unicode inside project)
    out_bam = tmp_path / "bamini_song.pptx"
    export_project_to_pptx(proj, out_bam, encoding_override="bamini")
    prs_b = Presentation(str(out_bam))
    bam_text = prs_b.slides[1].shapes[0].text_frame.text
    assert find_unconverted_tamil_chars(bam_text) == []
    assert bam_text == unicode_to_bamini("தூய ஆவியானவரே\nபூமியெங்கும் உம் புகழ்")

    # Verify LibreOffice Impress opens and renders the PPTX cleanly if installed
    if shutil.which("soffice"):
        res = subprocess.run(
            ["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(tmp_path), str(exported)],
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert res.returncode == 0
        assert (tmp_path / "unicode_song.pdf").exists()
