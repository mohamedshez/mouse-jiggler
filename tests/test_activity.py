import os
from pathlib import Path
import threading
import unittest
from unittest.mock import patch

from mouse_jiggler.activity import (
    CIRCLE_SEGMENTS,
    JigglerService,
    KeepAwakeManager,
    _random_coordinate,
    _stroke_duration,
    build_pattern_path,
    run_jiggler,
)
from mouse_jiggler.config import (
    ALL_PATTERNS,
    PATTERN_CIRCLE,
    PATTERN_RANDOM,
    PATTERN_SIDE_TO_SIDE,
    PATTERN_UP_AND_DOWN,
    PATTERN_ZIGZAG,
    AppConfig,
    _resolve_base_dir,
)


class FakeKeepAwakeManager(KeepAwakeManager):
    def __init__(self) -> None:
        self._process = None
        self.started_with = None
        self.stop_calls = 0

    def start(self, target_pid=None):
        self.started_with = target_pid
        return True

    def stop(self):
        self.stop_calls += 1


class FakeThread:
    def __init__(self, *args, **kwargs) -> None:
        self.kwargs = kwargs
        self._alive = False
        self.join_calls = 0

    def start(self) -> None:
        self._alive = True

    def is_alive(self) -> bool:
        return self._alive

    def join(self, timeout=None) -> None:
        self.join_calls += 1
        self._alive = False


class ActivityTests(unittest.TestCase):
    def test_default_preset_is_the_calm_random_glide(self) -> None:
        config = AppConfig()
        default_preset = config.get_preset(config.default_preset_name)

        self.assertEqual(default_preset.name, "Balanced")
        self.assertEqual(default_preset.pattern, PATTERN_RANDOM)
        self.assertEqual(default_preset.pause_seconds, 15.0)
        self.assertEqual(config.pause_seconds, 15.0)
        self.assertEqual(config.get_preset("No such preset").name, "Balanced")

    def test_pattern_presets_repeat_quickly(self) -> None:
        config = AppConfig()

        self.assertEqual(config.get_preset("Zig-zag").pattern, PATTERN_ZIGZAG)
        self.assertEqual(config.get_preset("Zig-zag").pause_seconds, 5.0)
        self.assertEqual(config.get_preset("Side to side").pattern, PATTERN_SIDE_TO_SIDE)
        self.assertEqual(config.get_preset("Up and down").pattern, PATTERN_UP_AND_DOWN)
        self.assertEqual(config.get_preset("Subtle").pause_seconds, 30.0)
        self.assertEqual({preset.pattern for preset in config.activity_presets}, set(ALL_PATTERNS))

    def test_zigzag_path_alternates_up_and_down_then_returns(self) -> None:
        path = build_pattern_path(PATTERN_ZIGZAG, (500, 500), (1920, 1080), margin=20, size=100)

        self.assertEqual(path, [(450, 400), (500, 600), (550, 400), (600, 600), (500, 500)])

    def test_side_to_side_and_up_and_down_move_on_one_axis(self) -> None:
        sideways = build_pattern_path(PATTERN_SIDE_TO_SIDE, (500, 500), (1920, 1080), margin=20, size=200)
        vertical = build_pattern_path(PATTERN_UP_AND_DOWN, (500, 500), (1920, 1080), margin=20, size=200)

        self.assertEqual(sideways, [(300, 500), (700, 500), (300, 500), (700, 500), (500, 500)])
        self.assertEqual(vertical, [(500, 300), (500, 700), (500, 300), (500, 700), (500, 500)])

    def test_shaped_patterns_stay_on_screen_and_return_to_the_start(self) -> None:
        screen = (800, 600)
        start = (790, 10)  # right next to a corner

        for pattern in ALL_PATTERNS:
            if pattern == PATTERN_RANDOM:
                continue
            with self.subTest(pattern=pattern):
                path = build_pattern_path(pattern, start, screen, margin=0, size=300)
                self.assertGreaterEqual(len(path), 2)
                self.assertEqual(path[-1], start)
                for x_coord, y_coord in path:
                    self.assertTrue(0 <= x_coord < 800 and 0 <= y_coord < 600, (x_coord, y_coord))

    def test_circle_is_one_stroke_split_into_segments(self) -> None:
        path = build_pattern_path(PATTERN_CIRCLE, (500, 500), (1920, 1080), margin=0, size=100)

        self.assertEqual(len(path), CIRCLE_SEGMENTS)
        self.assertEqual(path[CIRCLE_SEGMENTS // 2 - 1], (300, 500))  # far side of the circle
        self.assertAlmostEqual(_stroke_duration(PATTERN_CIRCLE, 1.2), 0.1)
        self.assertEqual(_stroke_duration(PATTERN_ZIGZAG, 0.12), 0.12)

    def test_run_jiggler_draws_the_whole_pattern_before_pausing(self) -> None:
        config = AppConfig(
            pattern=PATTERN_SIDE_TO_SIDE,
            movement_size=100,
            margin=0,
            pause_seconds=5.0,
            move_duration=0.15,
            use_keyboard_nudge=False,
        )

        class StopLoop(Exception):
            pass

        with patch("mouse_jiggler.activity.pyautogui.size", return_value=(1920, 1080)), \
             patch("mouse_jiggler.activity.pyautogui.position", return_value=(500, 500)), \
             patch("mouse_jiggler.activity.pyautogui.moveTo") as mock_move, \
             patch("mouse_jiggler.activity.pyautogui.press") as mock_press, \
             patch("mouse_jiggler.activity.sleep", side_effect=StopLoop()) as mock_sleep:
            with self.assertRaises(StopLoop):
                run_jiggler(config)

        self.assertEqual(
            [call.args for call in mock_move.call_args_list],
            [(400, 500, 0.15), (600, 500, 0.15), (400, 500, 0.15), (600, 500, 0.15), (500, 500, 0.15)],
        )
        mock_press.assert_not_called()
        mock_sleep.assert_called_once_with(5.0)

    def test_worker_does_nothing_once_stopped(self) -> None:
        stop_event = threading.Event()
        stop_event.set()

        with patch("mouse_jiggler.activity.pyautogui.size", return_value=(1920, 1080)), \
             patch("mouse_jiggler.activity.pyautogui.moveTo") as mock_move, \
             patch("mouse_jiggler.activity.pyautogui.press") as mock_press:
            run_jiggler(AppConfig(), stop_event)

        mock_move.assert_not_called()
        mock_press.assert_not_called()

    def test_worker_stops_during_the_pause_without_waiting_it_out(self) -> None:
        stop_event = threading.Event()
        config = AppConfig(pause_seconds=300.0, use_keyboard_nudge=False)

        with patch("mouse_jiggler.activity.pyautogui.size", return_value=(1920, 1080)), \
             patch("mouse_jiggler.activity.pyautogui.moveTo", side_effect=lambda *args, **kwargs: stop_event.set()) as mock_move:
            run_jiggler(config, stop_event)  # returns at once instead of pausing for 300 seconds

        mock_move.assert_called_once()

    def test_real_worker_thread_starts_and_stops(self) -> None:
        service = JigglerService(AppConfig(pause_seconds=300.0, use_keyboard_nudge=False), keep_awake_manager=FakeKeepAwakeManager())

        with patch("mouse_jiggler.activity.pyautogui.size", return_value=(1920, 1080)), \
             patch("mouse_jiggler.activity.pyautogui.moveTo"):
            self.assertTrue(service.start())
            self.assertTrue(service.is_running)
            self.assertFalse(service.start())
            worker = service._thread

            service.stop()

        self.assertFalse(service.is_running)
        self.assertFalse(worker.is_alive())

    def test_run_jiggler_uses_one_pause_per_cycle(self) -> None:
        config = AppConfig(pause_seconds=15.0, move_duration=0.25, use_keyboard_nudge=True)

        class StopLoop(Exception):
            pass

        sleep_calls = []
        pressed_keys = []

        def fake_sleep(seconds):
            sleep_calls.append(seconds)
            raise StopLoop()

        with patch("mouse_jiggler.activity.pyautogui.size", return_value=(1920, 1080)), \
             patch("mouse_jiggler.activity.pyautogui.moveTo") as mock_move, \
             patch("mouse_jiggler.activity.pyautogui.press", side_effect=lambda key: pressed_keys.append(key)), \
             patch("mouse_jiggler.activity.sleep", side_effect=fake_sleep), \
             patch("mouse_jiggler.activity.randint", side_effect=[100, 200]):
            with self.assertRaises(StopLoop):
                run_jiggler(config)

        mock_move.assert_called_once_with(100, 200, 0.25)
        self.assertEqual(pressed_keys, list(config.key_sequence))
        self.assertEqual(sleep_calls, [15.0])

    def test_runtime_settings_are_clamped_to_safe_ranges(self) -> None:
        config = AppConfig()
        updated = config.with_runtime_settings(
            pause_seconds=0.1,
            move_duration=99.0,
            margin=999,
            use_keyboard_nudge=False,
        )

        self.assertEqual(updated.pause_seconds, config.min_pause_seconds)
        self.assertEqual(updated.move_duration, config.max_move_duration)
        self.assertEqual(updated.margin, config.max_margin)
        self.assertFalse(updated.use_keyboard_nudge)

    def test_random_coordinate_stays_within_screen(self) -> None:
        for _ in range(100):
            coordinate = _random_coordinate(limit=25, margin=50)
            self.assertGreaterEqual(coordinate, 0)
            self.assertLess(coordinate, 25)

    def test_service_start_and_stop_manage_process_and_keep_awake(self) -> None:
        fake_keep_awake = FakeKeepAwakeManager()
        service = JigglerService(AppConfig(), keep_awake_manager=fake_keep_awake)

        with patch("mouse_jiggler.activity.threading.Thread", FakeThread):
            started = service.start()
            self.assertTrue(started)
            self.assertTrue(service.is_running)
            self.assertEqual(fake_keep_awake.started_with, os.getpid())

            service.stop()
            self.assertFalse(service.is_running)
            self.assertEqual(fake_keep_awake.stop_calls, 1)

    def test_service_start_accepts_runtime_config_override(self) -> None:
        fake_keep_awake = FakeKeepAwakeManager()
        service = JigglerService(AppConfig(), keep_awake_manager=fake_keep_awake)
        runtime_config = AppConfig().with_runtime_settings(
            pause_seconds=9.0,
            move_duration=0.5,
            margin=25,
            use_keyboard_nudge=False,
        )

        with patch("mouse_jiggler.activity.threading.Thread", FakeThread):
            started = service.start(runtime_config)

        self.assertTrue(started)
        self.assertEqual(service.config.pause_seconds, 9.0)
        self.assertFalse(service.config.use_keyboard_nudge)
        service.stop()

    def test_stop_is_safe_when_service_was_never_started(self) -> None:
        fake_keep_awake = FakeKeepAwakeManager()
        service = JigglerService(AppConfig(), keep_awake_manager=fake_keep_awake)

        service.stop()

        self.assertFalse(service.is_running)
        self.assertEqual(fake_keep_awake.stop_calls, 1)

    @patch("mouse_jiggler.activity.sys.platform", "win32")
    def test_keep_awake_sets_and_clears_windows_execution_state(self) -> None:
        manager = KeepAwakeManager()

        with patch("mouse_jiggler.activity._set_windows_execution_state", return_value=True) as mock_set_state:
            self.assertTrue(manager.start(4321))
            mock_set_state.assert_called_once_with(0x80000003)

            manager.stop()
            self.assertEqual(mock_set_state.call_args_list[-1].args, (0x80000000,))

            manager.stop()
            self.assertEqual(mock_set_state.call_count, 2)

    def test_bundled_app_reads_assets_from_pyinstaller_folder(self) -> None:
        with patch("mouse_jiggler.config.sys._MEIPASS", "/bundle", create=True):
            self.assertEqual(_resolve_base_dir(), Path("/bundle"))


if __name__ == "__main__":
    unittest.main()

