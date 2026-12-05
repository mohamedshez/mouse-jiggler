from __future__ import annotations

import logging
import sys
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Optional

# Movement patterns the jiggler can draw with the mouse.
PATTERN_RANDOM = "random"
PATTERN_NUDGE = "nudge"
PATTERN_ZIGZAG = "zigzag"
PATTERN_SIDE_TO_SIDE = "side_to_side"
PATTERN_UP_AND_DOWN = "up_and_down"
PATTERN_CIRCLE = "circle"
ALL_PATTERNS = (
    PATTERN_RANDOM,
    PATTERN_NUDGE,
    PATTERN_ZIGZAG,
    PATTERN_SIDE_TO_SIDE,
    PATTERN_UP_AND_DOWN,
    PATTERN_CIRCLE,
)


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
    pattern: str = PATTERN_RANDOM
    movement_size: int = 200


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
    pattern: str = PATTERN_RANDOM
    movement_size: int = 200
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
    min_movement_size: int = 5
    max_movement_size: int = 800
    # Shift alone counts as keyboard activity and never types anything.
    key_sequence: tuple[str, ...] = ("shift",)
    icon_path: Path = field(default_factory=lambda: ASSETS_DIR / "mouse-icon.ico")
    log_level: int = logging.INFO
    log_format: str = "%(asctime)s - %(levelname)s - %(message)s"
    theme_mode_options: tuple[str, ...] = ("Auto", "Light", "Dark")
    default_theme_mode: str = "Auto"
    activity_presets: tuple[ActivityPreset, ...] = (
        ActivityPreset(
            name="Balanced",
            description="Glides to a random spot every 15 seconds. Best for everyday use.",
            pause_seconds=15.0,
            move_duration=0.25,
            margin=50,
            pattern=PATTERN_RANDOM,
        ),
        ActivityPreset(
            name="Subtle",
            description="A tiny nudge every 30 seconds. Barely noticeable while you work.",
            pause_seconds=30.0,
            move_duration=0.12,
            margin=0,
            pattern=PATTERN_NUDGE,
            movement_size=10,
        ),
        ActivityPreset(
            name="Zig-zag",
            description="A fast zig-zag up and down every 5 seconds.",
            pause_seconds=5.0,
            move_duration=0.12,
            margin=20,
            pattern=PATTERN_ZIGZAG,
            movement_size=150,
        ),
        ActivityPreset(
            name="Side to side",
            description="Sweeps left and right every 5 seconds.",
            pause_seconds=5.0,
            move_duration=0.15,
            margin=20,
            pattern=PATTERN_SIDE_TO_SIDE,
            movement_size=200,
        ),
        ActivityPreset(
            name="Up and down",
            description="Sweeps up and down every 5 seconds.",
            pause_seconds=5.0,
            move_duration=0.15,
            margin=20,
            pattern=PATTERN_UP_AND_DOWN,
            movement_size=200,
        ),
        ActivityPreset(
            name="Circle",
            description="Draws a smooth circle every 10 seconds.",
            pause_seconds=10.0,
            move_duration=1.5,
            margin=20,
            pattern=PATTERN_CIRCLE,
            movement_size=120,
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
        pattern: Optional[str] = None,
        movement_size: Optional[int] = None,
    ) -> "AppConfig":
        """Create a validated runtime configuration from UI-provided values."""
        safe_pause = min(max(pause_seconds, self.min_pause_seconds), self.max_pause_seconds)
        safe_duration = min(max(move_duration, self.min_move_duration), self.max_move_duration)
        safe_margin = min(max(margin, self.min_margin), self.max_margin)
        safe_pattern = pattern if pattern in ALL_PATTERNS else self.pattern
        requested_size = self.movement_size if movement_size is None else movement_size
        safe_size = min(max(requested_size, self.min_movement_size), self.max_movement_size)

        return replace(
            self,
            pause_seconds=safe_pause,
            move_duration=safe_duration,
            margin=safe_margin,
            pattern=safe_pattern,
            movement_size=safe_size,
            use_keyboard_nudge=use_keyboard_nudge,
        )

