from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from mouse_jiggler.preferences import PreferenceStore, UserPreferences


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


if __name__ == "__main__":
    unittest.main()

