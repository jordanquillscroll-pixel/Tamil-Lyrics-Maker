"""Project persistence (.tlppt), autosave, crash recovery, and user settings."""
from __future__ import annotations

import json
import os
import tempfile
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .models import ProjectData

PROJECT_EXTENSION = ".tlppt"
MAX_RECENT_PROJECTS = 12


def get_app_data_dir() -> Path:
    base = Path.home() / ".tamil_lyrics_ppt_maker"
    base.mkdir(parents=True, exist_ok=True)
    return base


@dataclass
class AppSettings:
    """Persistent application preferences."""

    theme: str = "light"  # "light" | "dark"
    default_font: str = "Noto Sans Tamil"
    default_min_lines: int = 4
    default_max_lines: int = 6
    autosave_enabled: bool = True
    autosave_interval_sec: int = 30
    backup_folder: str = field(default_factory=lambda: str(get_app_data_dir() / "backups"))
    presentation_transitions: bool = True
    presentation_auto_advance_sec: int = 0  # 0 = off
    recent_projects: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AppSettings":
        valid = {f.name for f in cls.__dataclass_fields__.values()}
        filtered = {k: v for k, v in (data or {}).items() if k in valid}
        return cls(**filtered)


class ProjectManager:
    """Handles saving, loading, autosaving, recovery, and recent projects."""

    def __init__(self, data_dir: Optional[Path] = None) -> None:
        self.data_dir = data_dir or get_app_data_dir()
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.config_path = self.data_dir / "settings.json"
        self.recovery_path = self.data_dir / "recovery_autosave.tlppt"
        self.settings = self.load_settings()

    # ------------------------------------------------------------------
    # Settings & Recent Projects
    # ------------------------------------------------------------------
    def load_settings(self) -> AppSettings:
        if not self.config_path.exists():
            return AppSettings()
        try:
            with open(self.config_path, "r", encoding="utf-8") as fh:
                return AppSettings.from_dict(json.load(fh))
        except Exception:
            return AppSettings()

    def save_settings(self) -> None:
        self._atomic_write_json(self.config_path, self.settings.to_dict())

    def add_recent_project(self, file_path: str | Path) -> None:
        p_str = str(Path(file_path).resolve())
        recents = [r for r in self.settings.recent_projects if r != p_str]
        recents.insert(0, p_str)
        self.settings.recent_projects = recents[:MAX_RECENT_PROJECTS]
        self.save_settings()

    def get_existing_recent_projects(self) -> List[str]:
        return [p for p in self.settings.recent_projects if Path(p).exists()]

    # ------------------------------------------------------------------
    # Project Save / Open
    # ------------------------------------------------------------------
    def save_project(self, project: ProjectData, file_path: str | Path) -> Path:
        target = Path(file_path)
        if target.suffix.lower() != PROJECT_EXTENSION:
            target = target.with_suffix(PROJECT_EXTENSION)
        target.parent.mkdir(parents=True, exist_ok=True)
        project.touch()
        self._atomic_write_json(target, project.to_dict())
        self.add_recent_project(target)
        return target

    def load_project(self, file_path: str | Path) -> ProjectData:
        src = Path(file_path)
        with open(src, "r", encoding="utf-8") as fh:
            raw = json.load(fh)
        project = ProjectData.from_dict(raw)
        self.add_recent_project(src)
        return project

    # ------------------------------------------------------------------
    # Autosave & Crash Recovery
    # ------------------------------------------------------------------
    def write_autosave(self, project: ProjectData, linked_path: Optional[str] = None) -> None:
        payload = {
            "linked_path": linked_path,
            "project": project.to_dict(),
        }
        self._atomic_write_json(self.recovery_path, payload)

    def has_recovery_data(self) -> bool:
        return self.recovery_path.exists() and self.recovery_path.stat().st_size > 10

    def load_recovery_data(self) -> Optional[Tuple[ProjectData, Optional[str]]]:
        if not self.has_recovery_data():
            return None
        try:
            with open(self.recovery_path, "r", encoding="utf-8") as fh:
                payload = json.load(fh)
            proj = ProjectData.from_dict(payload["project"])
            return proj, payload.get("linked_path")
        except Exception:
            return None

    def clear_recovery_data(self) -> None:
        try:
            if self.recovery_path.exists():
                self.recovery_path.unlink()
        except Exception:
            pass

    @staticmethod
    def _atomic_write_json(path: Path, data: Dict[str, Any]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(prefix=".tmp_", suffix=".json", dir=str(path.parent))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(data, fh, ensure_ascii=False, indent=2)
            os.replace(tmp_name, path)
        except Exception:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
            raise
