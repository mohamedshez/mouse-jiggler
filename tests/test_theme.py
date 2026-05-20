import unittest
from unittest.mock import patch

from mouse_jiggler.theme import AUTO_THEME, DARK_THEME, LIGHT_THEME, detect_system_theme, normalize_theme_mode, resolve_theme_mode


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


if __name__ == "__main__":
    unittest.main()

