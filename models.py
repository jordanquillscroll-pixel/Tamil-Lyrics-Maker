"""Data models for Tamil Lyrics PPT Maker projects, slides, and styling."""
from __future__ import annotations

import copy
import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Any, Dict, List, Optional


@dataclass
class SlideStyle:
    """Visual styling and layout settings for a slide (or presentation default)."""

    background_mode: str = "solid"  # "solid" | "gradient"
    background_color: str = "#000000"
    gradient_end_color: str = "#1E3A8A"
    gradient_angle: int = 135  # degrees

    text_color: str = "#FFFFFF"
    font_family: str = "Bamini"
    font_size: int = 54
    bold: bool = True

    alignment: str = "center"  # "left" | "center" | "right"
    vertical_alignment: str = "middle"  # "top" | "middle" | "bottom"
    line_spacing: float = 1.25
    letter_spacing: float = 0.0  # points

    margin_left: float = 0.55  # inches
    margin_right: float = 0.55
    margin_top: float = 0.45
    margin_bottom: float = 0.45
    offset_x: float = 0.0  # inches
    offset_y: float = 0.0  # inches

    auto_fit: bool = True  # Auto-maximize font size to fill slide cleanly
    max_auto_font_size: int = 96
    encoding: str = "bamini"  # "bamini" | "unicode"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SlideStyle":
        valid_fields = {f.name for f in cls.__dataclass_fields__.values()}
        filtered = {k: v for k, v in (data or {}).items() if k in valid_fields}
        return cls(**filtered)

    def clone(self) -> "SlideStyle":
        return copy.deepcopy(self)


@dataclass
class SlideDimensions:
    """Slide aspect ratio and physical dimensions in inches."""

    preset: str = "16:9"  # "16:9" | "4:3" | "custom"
    width_in: float = 13.333
    height_in: float = 7.5

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SlideDimensions":
        valid_fields = {f.name for f in cls.__dataclass_fields__.values()}
        filtered = {k: v for k, v in (data or {}).items() if k in valid_fields}
        return cls(**filtered)

    @classmethod
    def widescreen_16_9(cls) -> "SlideDimensions":
        return cls(preset="16:9", width_in=13.333, height_in=7.5)

    @classmethod
    def standard_4_3(cls) -> "SlideDimensions":
        return cls(preset="4:3", width_in=10.0, height_in=7.5)


@dataclass
class SlideItem:
    """Single lyric slide. Always preserves canonical Unicode Tamil text."""

    unicode_text: str = ""
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    use_custom_style: bool = False
    style_override: Optional[SlideStyle] = None

    def effective_style(self, default_style: SlideStyle) -> SlideStyle:
        if self.use_custom_style and self.style_override is not None:
            return self.style_override
        return default_style

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "unicode_text": self.unicode_text,
            "use_custom_style": self.use_custom_style,
            "style_override": self.style_override.to_dict() if self.style_override else None,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SlideItem":
        override_raw = data.get("style_override")
        return cls(
            id=data.get("id") or uuid.uuid4().hex[:12],
            unicode_text=data.get("unicode_text", ""),
            use_custom_style=bool(data.get("use_custom_style", False)),
            style_override=SlideStyle.from_dict(override_raw) if override_raw else None,
        )

    def clone(self) -> "SlideItem":
        return copy.deepcopy(self)


@dataclass
class ProjectData:
    """Complete native editable project (.tlppt)."""

    name: str = "Untitled Song"
    raw_lyrics: str = ""
    split_mode: str = "auto"  # "auto" | "manual"
    min_lines_per_slide: int = 4
    max_lines_per_slide: int = 6
    dimensions: SlideDimensions = field(default_factory=SlideDimensions.widescreen_16_9)
    default_style: SlideStyle = field(default_factory=SlideStyle)
    slides: List[SlideItem] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))
    schema_version: int = 1

    def touch(self) -> None:
        self.updated_at = datetime.now().isoformat(timespec="seconds")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "name": self.name,
            "raw_lyrics": self.raw_lyrics,
            "split_mode": self.split_mode,
            "min_lines_per_slide": self.min_lines_per_slide,
            "max_lines_per_slide": self.max_lines_per_slide,
            "dimensions": self.dimensions.to_dict(),
            "default_style": self.default_style.to_dict(),
            "slides": [s.to_dict() for s in self.slides],
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ProjectData":
        return cls(
            schema_version=int(data.get("schema_version", 1)),
            name=data.get("name", "Untitled Song"),
            raw_lyrics=data.get("raw_lyrics", ""),
            split_mode=data.get("split_mode", "auto"),
            min_lines_per_slide=int(data.get("min_lines_per_slide", 4)),
            max_lines_per_slide=int(data.get("max_lines_per_slide", 6)),
            dimensions=SlideDimensions.from_dict(data.get("dimensions", {})),
            default_style=SlideStyle.from_dict(data.get("default_style", {})),
            slides=[SlideItem.from_dict(s) for s in data.get("slides", [])],
            created_at=data.get("created_at", datetime.now().isoformat(timespec="seconds")),
            updated_at=data.get("updated_at", datetime.now().isoformat(timespec="seconds")),
        )

    def clone(self) -> "ProjectData":
        return copy.deepcopy(self)
