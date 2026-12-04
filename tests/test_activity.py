from pathlib import Path
import unittest
from unittest.mock import patch

from mouse_jiggler.activity import JigglerService, KeepAwakeManager, _random_coordinate, run_jiggler
from mouse_jiggler.config import AppConfig, _resolve_base_dir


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


class FakeProcess:
    def __init__(self, *args, **kwargs) -> None:
        self.args = args
        self.kwargs = kwargs
        self.pid = 4321
        self._alive = False
        self.terminate_calls = 0
        self.kill_calls = 0
        self.join_calls = 0

    def start(self) -> None:
        self._alive = True

    def is_alive(self) -> bool:
        return self._alive

    def terminate(self) -> None:
        self.terminate_calls += 1
        self._alive = False

    def kill(self) -> None:
        self.kill_calls += 1
        self._alive = False

    def join(self, timeout=None) -> None:
        self.join_calls += 1


class ActivityTests(unittest.TestCase):
    def test_default_preset_uses_calmer_timing(self) -> None:
        config = AppConfig()
        default_preset = config.get_preset(config.default_preset_name)
        active_preset = config.get_preset("Active")
        gentle_preset = config.get_preset("Gentle")

        self.assertEqual(default_preset.name, "Balanced")
        self.assertEqual(default_preset.pause_seconds, 15.0)
        self.assertEqual(config.pause_seconds, 15.0)
        self.assertEqual(active_preset.pause_seconds, 10.0)
        self.assertEqual(gentle_preset.pause_seconds, 30.0)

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

        with patch("mouse_jiggler.activity.multiprocessing.Process", FakeProcess):
            started = service.start()
            self.assertTrue(started)
            self.assertTrue(service.is_running)
            self.assertEqual(fake_keep_awake.started_with, 4321)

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

        with patch("mouse_jiggler.activity.multiprocessing.Process", FakeProcess):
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

