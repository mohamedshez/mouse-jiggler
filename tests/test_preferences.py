from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from mouse_jiggler.preferences import PreferenceStore, UserPreferences, _default_preferences_path


class PreferenceStoreTests(unittest.TestCase):
    def test_round_trip_preferences_are_saved_and_loaded(self) -> None:
        with TemporaryDirectory() as temp_dir:
            store = PreferenceStore(Path(temp_dir) / "settings.json")
            preferences = UserPreferences(
                window_width=900,
                window_height=700,
                preset_name="Gentle",
                pause_seconds=20.0,
                move_duration=0.3,
                margin=80,
                movement_size=120,
                use_keyboard_nudge=False,
                theme_mode="Dark",
                advanced_mode=True,
            )

            store.save(preferences)
            loaded = store.load()

        self.assertEqual(loaded, preferences)

    def test_invalid_preferences_file_falls_back_to_defaults(self) -> None:
        with TemporaryDirectory() as temp_dir:
            settings_path = Path(temp_dir) / "settings.json"
            settings_path.write_text("{not valid json", encoding="utf-8")
            store = PreferenceStore(settings_path)

            loaded = store.load()

        self.assertEqual(loaded, UserPreferences())

    @patch("mouse_jiggler.preferences.sys.platform", "win32")
    def test_windows_preferences_live_in_appdata(self) -> None:
        with TemporaryDirectory() as temp_dir:
            with patch.dict("mouse_jiggler.preferences.os.environ", {"APPDATA": temp_dir}):
                settings_path = _default_preferences_path()

            self.assertEqual(settings_path, Path(temp_dir) / "Mouse Jiggler" / "settings.json")


if __name__ == "__main__":
    unittest.main()

