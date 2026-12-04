from __future__ import annotations

import subprocess
import sys
from dataclasses import dataclass


@dataclass(frozen=True)
class ThemePalette:
    """Colors used to render the application for a given theme."""

    page_background: str
    surface_background: str
    surface_border: str
    text_color: str
    secondary_text_color: str
    accent_color: str
    accent_text_color: str
    button_secondary_background: str
    button_secondary_text: str
    runtime_background: str
    runtime_text_color: str
    input_background: str
    input_text_color: str
    input_border: str


LIGHT_THEME = "Light"
DARK_THEME = "Dark"
AUTO_THEME = "Auto"


def normalize_theme_mode(theme_mode: str) -> str:
    """Return a supported appearance mode."""
    normalized = (theme_mode or AUTO_THEME).strip().capitalize()
    if normalized in {AUTO_THEME, LIGHT_THEME, DARK_THEME}:
        return normalized
    return AUTO_THEME


_WINDOWS_PERSONALIZE_KEY = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"


def _detect_windows_theme() -> str:
    """Read the Windows "app mode" setting (0 means dark) from the registry."""
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _WINDOWS_PERSONALIZE_KEY) as key:
            apps_use_light_theme, _value_type = winreg.QueryValueEx(key, "AppsUseLightTheme")
    except (ImportError, OSError):
        return LIGHT_THEME

    return DARK_THEME if apps_use_light_theme == 0 else LIGHT_THEME


def detect_system_theme() -> str:
    """Best-effort system theme detection with macOS and Windows support."""
    if sys.platform == "win32":
        return _detect_windows_theme()

    if sys.platform != "darwin":
        return LIGHT_THEME

    try:
        result = subprocess.run(
            ["defaults", "read", "-g", "AppleInterfaceStyle"],
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return LIGHT_THEME

    if result.returncode == 0 and "dark" in result.stdout.lower():
        return DARK_THEME
    return LIGHT_THEME


def resolve_theme_mode(theme_mode: str) -> str:
    """Resolve Auto/Light/Dark to a concrete theme name."""
    normalized = normalize_theme_mode(theme_mode)
    if normalized == AUTO_THEME:
        return detect_system_theme()
    return normalized


def palette_for_theme(theme_name: str, accent_color: str, secondary_text_color: str) -> ThemePalette:
    """Return the color palette for the resolved theme."""
    if resolve_theme_mode(theme_name) == DARK_THEME:
        return ThemePalette(
            page_background="#111827",
            surface_background="#1f2937",
            surface_border="#374151",
            text_color="#f9fafb",
            secondary_text_color="#cbd5e1",
            accent_color="#60a5fa",
            accent_text_color="#0f172a",
            button_secondary_background="#374151",
            button_secondary_text="#f9fafb",
            runtime_background="#1d4ed8",
            runtime_text_color="#eff6ff",
            input_background="#111827",
            input_text_color="#f9fafb",
            input_border="#4b5563",
        )

    return ThemePalette(
        page_background="#f4f6f8",
        surface_background="#ffffff",
        surface_border="#d6dce5",
        text_color="#111827",
        secondary_text_color=secondary_text_color,
        accent_color=accent_color,
        accent_text_color="#ffffff",
        button_secondary_background="#e5e7eb",
        button_secondary_text="#111827",
        runtime_background="#e5eefc",
        runtime_text_color=accent_color,
        input_background="#ffffff",
        input_text_color="#111827",
        input_border="#c8d1dc",
    )

