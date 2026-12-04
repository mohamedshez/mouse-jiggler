import sys
import unittest
from unittest.mock import MagicMock, patch

from mouse_jiggler.theme import (
    AUTO_THEME,
    DARK_THEME,
    LIGHT_THEME,
    _detect_windows_theme,
    detect_system_theme,
    normalize_theme_mode,
    resolve_theme_mode,
)


class ThemeTests(unittest.TestCase):
    def test_normalize_theme_mode_accepts_supported_values(self) -> None:
        self.assertEqual(normalize_theme_mode("dark"), DARK_THEME)
        self.assertEqual(normalize_theme_mode("Light"), LIGHT_THEME)
        self.assertEqual(normalize_theme_mode("unknown"), AUTO_THEME)

    @patch("mouse_jiggler.theme.sys.platform", "darwin")
    @patch("mouse_jiggler.theme.subprocess.run")
    def test_detect_system_theme_returns_dark_on_macos_dark_mode(self, mock_run) -> None:
        mock_run.return_value.returncode = 0
        mock_run.return_value.stdout = "Dark\n"

        self.assertEqual(detect_system_theme(), DARK_THEME)

    @patch("mouse_jiggler.theme.sys.platform", "darwin")
    @patch("mouse_jiggler.theme.subprocess.run")
    def test_resolve_theme_mode_auto_falls_back_to_light_when_not_dark(self, mock_run) -> None:
        mock_run.return_value.returncode = 1
        mock_run.return_value.stdout = ""

        self.assertEqual(resolve_theme_mode(AUTO_THEME), LIGHT_THEME)

    @patch("mouse_jiggler.theme.sys.platform", "win32")
    def test_detect_system_theme_reads_windows_app_mode(self) -> None:
        with patch("mouse_jiggler.theme._detect_windows_theme", return_value=DARK_THEME) as mock_detect:
            self.assertEqual(detect_system_theme(), DARK_THEME)
        mock_detect.assert_called_once_with()

    def test_windows_theme_maps_registry_value_to_theme(self) -> None:
        for registry_value, expected in ((0, DARK_THEME), (1, LIGHT_THEME)):
            fake_winreg = MagicMock()
            fake_winreg.QueryValueEx.return_value = (registry_value, 4)
            with patch.dict(sys.modules, {"winreg": fake_winreg}):
                self.assertEqual(_detect_windows_theme(), expected)

    def test_windows_theme_falls_back_to_light_when_registry_key_is_missing(self) -> None:
        fake_winreg = MagicMock()
        fake_winreg.OpenKey.side_effect = OSError("missing key")
        with patch.dict(sys.modules, {"winreg": fake_winreg}):
            self.assertEqual(_detect_windows_theme(), LIGHT_THEME)


if __name__ == "__main__":
    unittest.main()

