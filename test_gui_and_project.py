"""Headless PySide6 GUI, Auto-Maximize, PPTX Import, Undo/Redo, and Project persistence tests."""
from pathlib import Path

from PySide6.QtWidgets import QApplication

from src.core.models import ProjectData, SlideDimensions, SlideItem, SlideStyle
from src.core.pptx_exporter import compute_autofit_font_size, export_project_to_pptx
from src.core.pptx_importer import import_pptx_to_project
from src.core.project_manager import ProjectManager
from src.ui.main_window import MainWindow


def _get_app():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_auto_maximize_scales_up_short_slides_and_fits_long_slides():
    # 3 short lines on a 16:9 slide should scale UP boldly (e.g. >= 65pt)
    short_text = "ஆண்டவரே என் ஆயன்\nஎனக்குக் குறைவு\nஏதுமில்லை"
    short_pt = compute_autofit_font_size(
        short_text, box_width_in=12.2, box_height_in=6.6, maximize=True, max_pt=96
    )
    assert short_pt >= 65

    # 6 longer lines should scale DOWN enough to fit cleanly without overflowing
    long_text = "\n".join([
        "பசும்புல் வெளியில் என்னை இளைப்பாறச் செய்கிறார்",
        "அமைதியான நீர்நிலைகளுக்கு அழைத்துச் செல்கிறார்",
        "என் ஆன்மாவைப் புதுப்பிக்கின்றார் ஆண்டவரே",
        "தம் பெயரின் பொருட்டு என்னை நீதி வழியில் நடத்துகிறார்",
        "இருள் சூழ்ந்த பள்ளத்தாக்கில் நான் நடக்க நேர்ந்தாலும்",
        "தீமை எதற்கும் அஞ்சிடேன் ஏனெனில் நீர் என்னோடு இருக்கிறீர்",
    ])
    long_pt = compute_autofit_font_size(
        long_text, box_width_in=12.2, box_height_in=6.6, maximize=True, max_pt=96
    )
    assert 22 <= long_pt < short_pt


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
            encoding="unicode",
            auto_fit=False,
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


def test_full_desktop_workflow_headless(tmp_path: Path):
    _get_app()
    pm = ProjectManager(data_dir=tmp_path / "appdata")
    win = MainWindow(project_manager=pm)

    # Default encoding is Bamini + Auto-Maximize enabled
    assert win.project.default_style.encoding == "bamini"
    assert win.project.default_style.auto_fit is True

    # Paste Tamil Unicode lyrics and generate slides
    sample_lyrics = "\n".join([f"துதிப்போம் ஆண்டவரை வரி {i}" for i in range(1, 10)])
    win._on_generate_slides("Sunday Mass Hymn", sample_lyrics, "auto", 4, 6)
    assert len(win.project.slides) == 2

    # Duplicate, Undo, Redo, Delete
    win.action_duplicate_slide()
    assert len(win.project.slides) == 3

    win.action_undo()
    assert len(win.project.slides) == 2

    win.action_redo()
    assert len(win.project.slides) == 3

    win.action_delete_slide()
    assert len(win.project.slides) == 2

    # Save and reload native .tlppt project + autosave recovery
    proj_file = tmp_path / "hymn.tlppt"
    pm.save_project(win.project, proj_file)
    reloaded = pm.load_project(proj_file)
    assert reloaded.name == "Sunday Mass Hymn"

    pm.write_autosave(win.project, str(proj_file))
    assert pm.has_recovery_data()
    rec_proj, linked = pm.load_recovery_data()
    assert rec_proj.name == "Sunday Mass Hymn"
    assert linked == str(proj_file)

    win.close()
