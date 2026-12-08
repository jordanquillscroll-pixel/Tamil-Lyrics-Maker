"""Tamil font discovery, custom TTF/OTF importing, and Qt registration."""
from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Dict, List, Tuple

from PySide6.QtGui import QFontDatabase


# Well-known Tamil font name patterns (Unicode and legacy Bamini)
TAMIL_UNICODE_HINTS = (
    "tamil",
    "latha",
    "nirmala",
    "vijaya",
    "noto sans tamil",
    "noto serif tamil",
    "mukta malar",
    "catamaran",
    "kavivanar",
    "hind madurai",
    "arimo",
    "lohit tamil",
    "samyak tamil",
    "tau-",
    "uni ",
    "tamu",
)

BAMINI_FONT_HINTS = (
    "bamini",
    "baamini",
    "sri-tsc",
)


def get_custom_fonts_dir() -> Path:
    """Return persistent directory for user-imported TTF/OTF fonts."""
    base = Path.home() / ".tamil_lyrics_ppt_maker" / "fonts"
    base.mkdir(parents=True, exist_ok=True)
    return base


class FontManager:
    """Manages system Tamil fonts and user-imported custom TTF/OTF fonts."""

    def __init__(self, bundled_fonts_dir: Path | None = None) -> None:
        self.custom_dir = get_custom_fonts_dir()
        self.bundled_dir = bundled_fonts_dir
        self._loaded_custom_families: Dict[str, str] = {}  # family -> file_path
        self.load_all_custom_fonts()

    def load_all_custom_fonts(self) -> List[str]:
        """Register all custom and bundled TTF/OTF fonts with QFontDatabase."""
        loaded: List[str] = []
        dirs = [self.custom_dir]
        if self.bundled_dir and self.bundled_dir.exists():
            dirs.append(self.bundled_dir)

        for folder in dirs:
            for ext in ("*.ttf", "*.otf", "*.TTF", "*.OTF"):
                for font_file in folder.glob(ext):
                    families = self._register_font_file(font_file)
                    loaded.extend(families)
        return loaded

    def _register_font_file(self, font_path: Path) -> List[str]:
        font_id = QFontDatabase.addApplicationFont(str(font_path))
        if font_id < 0:
            return []
        families = QFontDatabase.applicationFontFamilies(font_id)
        for fam in families:
            self._loaded_custom_families[fam] = str(font_path)
        return list(families)

    def import_custom_font(self, source_path: str) -> Tuple[bool, str, List[str]]:
        """Copy a TTF/OTF font into the app's custom fonts folder and register it."""
        src = Path(source_path)
        if not src.exists():
            return False, f"Font file not found: {source_path}", []
        if src.suffix.lower() not in (".ttf", ".otf"):
            return False, "Only .TTF and .OTF font files are supported.", []

        dest = self.custom_dir / src.name
        try:
            if src.resolve() != dest.resolve():
                shutil.copy2(src, dest)
        except Exception as exc:
            return False, f"Could not copy font file: {exc}", []

        families = self._register_font_file(dest)
        if not families:
            return False, "Failed to load font into Qt font database (file may be corrupted).", []

        return True, f"Imported font: {', '.join(families)}", families

    def list_custom_fonts(self) -> Dict[str, str]:
        return dict(self._loaded_custom_families)

    def is_bamini_font(self, family: str) -> bool:
        low = (family or "").lower()
        return any(hint in low for hint in BAMINI_FONT_HINTS)

    def is_tamil_font(self, family: str) -> bool:
        low = (family or "").lower()
        if any(hint in low for hint in TAMIL_UNICODE_HINTS) or self.is_bamini_font(family):
            return True
        try:
            scripts = QFontDatabase.writingSystems(family)
            return QFontDatabase.WritingSystem.Tamil in scripts
        except Exception:
            return False

    def get_categorized_fonts(self) -> Tuple[List[str], List[str], List[str]]:
        """Return (tamil_fonts, bamini_and_custom_fonts, other_system_fonts)."""
        all_families = sorted(set(QFontDatabase.families()), key=str.lower)
        tamil_fonts: List[str] = []
        bamini_custom: List[str] = []
        other_fonts: List[str] = []

        for fam in all_families:
            if self.is_bamini_font(fam) or fam in self._loaded_custom_families:
                bamini_custom.append(fam)
            elif self.is_tamil_font(fam):
                tamil_fonts.append(fam)
            else:
                other_fonts.append(fam)

        # Ensure "Bamini" is always selectable even if user installs it later or exports for a PC with Bamini
        if not any(f.lower() == "bamini" for f in bamini_custom + tamil_fonts):
            bamini_custom.insert(0, "Bamini")

        return tamil_fonts, bamini_custom, other_fonts

    def get_default_tamil_font(self) -> str:
        """Pick the best available Tamil Unicode font on the current OS."""
        available = set(QFontDatabase.families())
        preferred = [
            "Noto Sans Tamil",
            "Nirmala UI",
            "Latha",
            "Noto Serif Tamil",
            "Vijaya",
            "Lohit Tamil",
            "Mukta Malar",
            "Catamaran",
        ]
        for fam in preferred:
            if fam in available:
                return fam
        tamil_fonts, _, _ = self.get_categorized_fonts()
        if tamil_fonts:
            return tamil_fonts[0]
        return "Arial"
