"""Headless PySide6 GUI, Undo/Redo, Project persistence, and Phone Sync integration tests."""
from pathlib import Path

from PySide6.QtWidgets import QApplication

from src.core.project_manager import ProjectManager
from src.ui.main_window import MainWindow


def _get_app():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_full_desktop_workflow_headless(tmp_path: Path):
    _get_app()
    pm = ProjectManager(data_dir=tmp_path / "appdata")
    win = MainWindow(project_manager=pm)

    # 1. Paste Tamil Unicode lyrics and generate slides
    sample_lyrics = "\n".join([f"துதிப்போம் ஆண்டவரை வரி {i}" for i in range(1, 10)])
    win._on_generate_slides("Sunday Mass Hymn", sample_lyrics, "auto", 4, 6)
    assert len(win.project.slides) == 2

    # 2. Duplicate, move, merge, split + Undo / Redo
    win.action_duplicate_slide()
    assert len(win.project.slides) == 3

    win.action_undo()
    assert len(win.project.slides) == 2

    win.action_redo()
    assert len(win.project.slides) == 3

    win.action_delete_slide()
    assert len(win.project.slides) == 2

    # 3. Simulate smartphone remote control + mobile lyrics edit sync
    win._on_remote_command("next", {})
    assert win.current_slide_idx == 1

    win._on_remote_command(
        "update_slides",
        {"slides": [{"id": win.project.slides[0].id, "text": "மொபைலில் திருத்தப்பட்ட பாடல்"}]},
    )
    assert len(win.project.slides) == 1
    assert win.project.slides[0].unicode_text == "மொபைலில் திருத்தப்பட்ட பாடல்"

    # 4. Save and reload native .tlppt project + autosave recovery
    proj_file = tmp_path / "hymn.tlppt"
    pm.save_project(win.project, proj_file)
    reloaded = pm.load_project(proj_file)
    assert reloaded.name == "Sunday Mass Hymn"
    assert reloaded.slides[0].unicode_text == "மொபைலில் திருத்தப்பட்ட பாடல்"

    pm.write_autosave(win.project, str(proj_file))
    assert pm.has_recovery_data()
    rec_proj, linked = pm.load_recovery_data()
    assert rec_proj.name == "Sunday Mass Hymn"
    assert linked == str(proj_file)

    win.close()
