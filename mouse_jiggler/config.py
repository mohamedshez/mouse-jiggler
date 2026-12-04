from __future__ import annotations

import logging
import sys
from dataclasses import dataclass, field, replace
from pathlib import Path


def _resolve_base_dir() -> Path:
    """Return the folder holding bundled resources.

    A PyInstaller build (the Windows .exe) unpacks its data files into the
    folder named by ``sys._MEIPASS``; a source checkout uses the repo root.
    """
    bundle_dir = getattr(sys, "_MEIPASS", None)
    if bundle_dir:
        return Path(bundle_dir)
    return Path(__file__).resolve().parent.parent


BASE_DIR = _resolve_base_dir()
ASSETS_DIR = BASE_DIR / "assets"


@dataclass(frozen=True)
class ActivityPreset:
    """Named jiggler settings exposed in the UI."""

    name: str
    description: str
    pause_seconds: float
    move_duration: float
    margin: int


@dataclass(frozen=True)
class AppConfig:
    """Application-wide settings."""

    app_title: str = "Mouse Jiggler"
    window_size: str = "540x560"
    background_color: str = "#f4f6f8"
    accent_color: str = "#2563eb"
    secondary_text_color: str = "#5b6470"
    margin: int = 50
    move_duration: float = 0.25
    pause_seconds: float = 15.0
    use_keyboard_nudge: bool = True
    status_indicator_diameter: int = 20
    status_off_color: str = "#ff0000"
    status_on_color: str = "#00cc00"
    min_pause_seconds: float = 1.0
    max_pause_seconds: float = 300.0
    min_move_duration: float = 0.0
    max_move_duration: float = 10.0
    min_margin: int = 0
    max_margin: int = 500
    key_sequence: tuple[str, ...] = ("shift", "b", "backspace")
    icon_path: Path = field(default_factory=lambda: ASSETS_DIR / "mouse-icon.ico")
    log_level: int = logging.INFO
    log_format: str = "%(asctime)s - %(levelname)s - %(message)s"
    theme_mode_options: tuple[str, ...] = ("Auto", "Light", "Dark")
    default_theme_mode: str = "Auto"
    activity_presets: tuple[ActivityPreset, ...] = (
        ActivityPreset(
            name="Gentle",
            description="Runs less often.",
            pause_seconds=30.0,
            move_duration=0.20,
            margin=80,
        ),
        ActivityPreset(
            name="Balanced",
            description="Best for everyday use.",
            pause_seconds=15.0,
            move_duration=0.25,
            margin=50,
        ),
        ActivityPreset(
            name="Active",
            description="Runs more often.",
            pause_seconds=10.0,
            move_duration=0.35,
            margin=35,
        ),
    )
    default_preset_name: str = "Balanced"

    def get_preset(self, preset_name: str) -> ActivityPreset:
        """Return the matching preset, or the default preset if not found."""
        for preset in self.activity_presets:
            if preset.name == preset_name:
                return preset

        for preset in self.activity_presets:
            if preset.name == self.default_preset_name:
                return preset

        return self.activity_presets[0]

    def with_runtime_settings(
        self,
        *,
        pause_seconds: float,
        move_duration: float,
        margin: int,
        use_keyboard_nudge: bool,
    ) -> "AppConfig":
        """Create a validated runtime configuration from UI-provided values."""
        safe_pause = min(max(pause_seconds, self.min_pause_seconds), self.max_pause_seconds)
        safe_duration = min(max(move_duration, self.min_move_duration), self.max_move_duration)
        safe_margin = min(max(margin, self.min_margin), self.max_margin)

        return replace(
            self,
            pause_seconds=safe_pause,
            move_duration=safe_duration,
            margin=safe_margin,
            use_keyboard_nudge=use_keyboard_nudge,
        )

