from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Optional

from .theme import AUTO_THEME, normalize_theme_mode


@dataclass(frozen=True)
class UserPreferences:
    """Persisted user preferences loaded on startup and saved on exit."""

    window_width: Optional[int] = None
    window_height: Optional[int] = None
    preset_name: str = "Balanced"
    pause_seconds: Optional[float] = None
    move_duration: Optional[float] = None
    margin: Optional[int] = None
    movement_size: Optional[int] = None
    use_keyboard_nudge: bool = True
    theme_mode: str = AUTO_THEME
    advanced_mode: bool = False

    @classmethod
    def from_dict(cls, data: dict) -> "UserPreferences":
        return cls(
            window_width=_safe_int(data.get("window_width")),
            window_height=_safe_int(data.get("window_height")),
            preset_name=str(data.get("preset_name") or "Balanced"),
            pause_seconds=_safe_float(data.get("pause_seconds")),
            move_duration=_safe_float(data.get("move_duration")),
            margin=_safe_int(data.get("margin")),
            movement_size=_safe_int(data.get("movement_size")),
            use_keyboard_nudge=bool(data.get("use_keyboard_nudge", True)),
            theme_mode=normalize_theme_mode(str(data.get("theme_mode") or AUTO_THEME)),
            advanced_mode=bool(data.get("advanced_mode", False)),
        )


class PreferenceStore:
    """Load and save preferences from disk."""

    def __init__(self, file_path: Optional[Path] = None) -> None:
        self._file_path = file_path or _default_preferences_path()

    def load(self) -> UserPreferences:
        if not self._file_path.exists():
            return UserPreferences()

        try:
            data = json.loads(self._file_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError, TypeError, ValueError):
            return UserPreferences()

        if not isinstance(data, dict):
            return UserPreferences()
        return UserPreferences.from_dict(data)

    def save(self, preferences: UserPreferences) -> None:
        self._file_path.parent.mkdir(parents=True, exist_ok=True)
        self._file_path.write_text(json.dumps(asdict(preferences), indent=2), encoding="utf-8")


def _default_preferences_path() -> Path:
    if sys.platform == "darwin":
        base_dir = Path.home() / "Library" / "Application Support" / "Mouse Jiggler"
    elif sys.platform == "win32":
        app_data = os.environ.get("APPDATA")
        roaming_dir = Path(app_data) if app_data else Path.home() / "AppData" / "Roaming"
        base_dir = roaming_dir / "Mouse Jiggler"
    else:
        base_dir = Path.home() / ".mouse-jiggler"
    return base_dir / "settings.json"


def _safe_int(value: object) -> Optional[int]:
    try:
        return int(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def _safe_float(value: object) -> Optional[float]:
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None

