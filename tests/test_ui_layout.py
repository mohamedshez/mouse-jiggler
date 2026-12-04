"""Layout checks that open the real window.

They are skipped where a usable Tk display is not available (for example the
Tk 8.5 that ships with macOS command line tools, or a headless Linux box).
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import tkinter as tk
import unittest

from mouse_jiggler.activity import JigglerService
from mouse_jiggler.config import AppConfig
from mouse_jiggler.preferences import PreferenceStore
from mouse_jiggler.ui import MouseJigglerApp


class WindowLayoutTests(unittest.TestCase):
    """All tests share one window: macOS Tk crashes when a process opens several."""

    @classmethod
    def setUpClass(cls) -> None:
        if tk.TkVersion < 8.6:
            raise unittest.SkipTest("needs Tk 8.6 or newer")

        cls._temp_dir = TemporaryDirectory()
        config = AppConfig()
        store = PreferenceStore(Path(cls._temp_dir.name) / "settings.json")
        try:
            cls.app = MouseJigglerApp(config, JigglerService(config), store)
        except tk.TclError as exc:
            cls._temp_dir.cleanup()
            raise unittest.SkipTest(f"no display available: {exc}")
        cls.root = cls.app._root

    @classmethod
    def tearDownClass(cls) -> None:
        cls.app._cancel_runtime_refresh()
        cls.app._cancel_theme_poll()
        cls.root.destroy()
        cls._temp_dir.cleanup()

    def setUp(self) -> None:
        self._settle()

    def _settle(self) -> None:
        for _ in range(3):
            self.root.update()

    def _show(self, view_mode: str) -> None:
        self.app._view_mode.set(view_mode)
        self.app._apply_view_mode()
        self._settle()

    def _needed_height(self) -> int:
        return self.app._scroll_body.winfo_reqheight()

    def _visible_height(self) -> int:
        return self.app._canvas.winfo_height()

    def assert_nothing_is_cut_off(self) -> None:
        if self._needed_height() > self._visible_height():
            self.assertTrue(self.app._scroll_visible, "content is taller than the window but cannot be scrolled")

    def test_simple_and_advanced_views_are_never_cut_off(self) -> None:
        for view_mode in ("Simple", "Advanced", "Simple"):
            with self.subTest(view_mode=view_mode):
                self._show(view_mode)
                self.assert_nothing_is_cut_off()

    def test_window_grows_to_fit_advanced_settings_when_the_screen_allows(self) -> None:
        self._show("Advanced")
        screen_limit = self.root.winfo_screenheight() - 120

        if self._needed_height() <= screen_limit:
            self.assertGreaterEqual(self._visible_height(), self._needed_height())
            self.assertFalse(self.app._scroll_visible)
        else:
            self.assertTrue(self.app._scroll_visible)

    def test_short_window_scrolls_to_the_last_setting(self) -> None:
        self._show("Advanced")
        self.root.geometry("540x380")
        self._settle()

        self.assertGreater(self._needed_height(), self._visible_height())
        self.assertTrue(self.app._scroll_visible)

        self.app._canvas.yview_moveto(1.0)
        self._settle()
        self.assertAlmostEqual(self.app._canvas.yview()[1], 1.0, places=2)

    def test_scrollbar_hides_again_when_everything_fits(self) -> None:
        self._show("Simple")
        self.root.geometry("540x380")
        self._settle()
        self.root.geometry(f"540x{self._needed_height() + 40}")
        self._settle()

        if self._visible_height() >= self._needed_height():
            self.assertFalse(self.app._scroll_visible)

    def test_both_themes_apply_without_errors(self) -> None:
        for theme_mode in ("Dark", "Light"):
            self.app._theme_mode.set(theme_mode)
            self.app._apply_theme(force=True)
            self._settle()

    def test_slider_and_value_box_stay_in_step(self) -> None:
        self._show("Advanced")
        scale = self.app._slider_scales[0]

        self.app._pause_seconds.set("42")
        self._settle()
        self.assertAlmostEqual(float(scale.get()), 42.0)

        scale.set(17.4)
        self._settle()
        self.assertEqual(self.app._pause_seconds.get(), "17")

    def test_choosing_a_preset_loads_its_settings(self) -> None:
        self.app._load_preset("Zig-zag")
        self._settle()

        self.assertEqual(self.app._pause_seconds.get(), "5")
        self.assertEqual(self.app._movement_size.get(), "150")
        self.assertFalse(self.app._size_scale.instate(["disabled"]))

        self.app._load_preset("Balanced")
        self._settle()
        self.assertTrue(self.app._size_scale.instate(["disabled"]))

        runtime_config = self.app._build_runtime_config()
        self.assertEqual(runtime_config.pattern, "random")


if __name__ == "__main__":
    unittest.main()
