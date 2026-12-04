from __future__ import annotations

import logging
import multiprocessing
import shutil
import subprocess
import sys
from random import randint
from time import sleep
from typing import Optional

import pyautogui

from .config import AppConfig

LOGGER = logging.getLogger(__name__)

# Allow motion/keypress even if the cursor reaches a corner.
pyautogui.FAILSAFE = False


def _random_coordinate(limit: int, margin: int) -> int:
    """Return a random coordinate that stays away from screen edges when possible."""
    max_index = max(0, limit - 1)
    lower_bound = min(margin, max_index)
    upper_bound = max(lower_bound, max_index - margin)
    return randint(lower_bound, upper_bound)


def run_jiggler(config: AppConfig) -> None:
    """Worker process that keeps the machine active.

    One cycle consists of a mouse move, optional keyboard activity, and then
    a single wait for ``config.pause_seconds`` before the next cycle.
    """
    pyautogui.FAILSAFE = False
    screen_width, screen_height = pyautogui.size()

    while True:
        x_coord = _random_coordinate(screen_width, config.margin)
        y_coord = _random_coordinate(screen_height, config.margin)
        pyautogui.moveTo(x_coord, y_coord, config.move_duration)

        if config.use_keyboard_nudge:
            for key in config.key_sequence:
                pyautogui.press(key)

        sleep(config.pause_seconds)


# SetThreadExecutionState flags (Windows).
_ES_CONTINUOUS = 0x80000000
_ES_SYSTEM_REQUIRED = 0x00000001
_ES_DISPLAY_REQUIRED = 0x00000002


def _set_windows_execution_state(flags: int) -> bool:
    """Ask Windows to keep (or stop keeping) the system and display awake."""
    try:
        import ctypes

        return bool(ctypes.windll.kernel32.SetThreadExecutionState(flags))
    except (AttributeError, OSError) as exc:
        LOGGER.warning("Unable to change the Windows keep-awake state: %s", exc)
        return False


class KeepAwakeManager:
    """Keep the computer awake while the jiggler runs.

    macOS uses the built-in ``caffeinate`` helper process. Windows uses
    ``SetThreadExecutionState``, which lasts until it is cleared or the app
    exits. Other platforms rely on the mouse movement alone.
    """

    def __init__(self) -> None:
        self._process: Optional[subprocess.Popen[bytes]] = None
        self._windows_state_active = False

    def start(self, target_pid: Optional[int] = None) -> bool:
        if sys.platform == "win32":
            self._windows_state_active = _set_windows_execution_state(
                _ES_CONTINUOUS | _ES_SYSTEM_REQUIRED | _ES_DISPLAY_REQUIRED
            )
            if self._windows_state_active:
                LOGGER.info("Started Windows keep-awake state")
            return self._windows_state_active

        if sys.platform != "darwin":
            return False

        self.stop()
        caffeinate_path = shutil.which("caffeinate")
        if not caffeinate_path:
            LOGGER.warning("macOS keep-awake helper is unavailable; continuing without sleep prevention")
            return False

        command = [caffeinate_path, "-i"]
        if target_pid is not None:
            command.extend(["-w", str(target_pid)])

        try:
            self._process = subprocess.Popen(
                command,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except OSError as exc:
            self._process = None
            LOGGER.warning("Unable to start macOS keep-awake helper: %s", exc)
            return False

        LOGGER.info("Started macOS keep-awake helper")
        return True

    def stop(self) -> None:
        if self._windows_state_active:
            _set_windows_execution_state(_ES_CONTINUOUS)
            self._windows_state_active = False

        process = self._process
        if process is None:
            return

        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=2)

        self._process = None


class JigglerService:
    """Start and stop the background jiggler process."""

    def __init__(self, config: AppConfig, keep_awake_manager: Optional[KeepAwakeManager] = None) -> None:
        self._config = config
        self._keep_awake_manager = keep_awake_manager or KeepAwakeManager()
        self._process: Optional[multiprocessing.Process] = None

    @property
    def is_running(self) -> bool:
        self._reset_stale_process()
        return self._process is not None

    @property
    def config(self) -> AppConfig:
        return self._config

    def start(self, config: Optional[AppConfig] = None) -> bool:
        if self.is_running:
            return False

        if config is not None:
            self._config = config

        LOGGER.info("Starting the jiggle process")
        process = multiprocessing.Process(target=run_jiggler, args=(self._config,), name="mouse-jiggler")
        process.start()

        if not process.is_alive():
            LOGGER.error("Failed to start the jiggle process")
            return False

        self._process = process
        self._keep_awake_manager.start(process.pid)
        LOGGER.info("Jiggle process started successfully")
        return True

    def stop(self) -> None:
        self._stop_process()
        self._keep_awake_manager.stop()

    def _reset_stale_process(self) -> None:
        if self._process is None:
            return

        if not self._process.is_alive():
            self._process.join(timeout=0)
            self._process = None

    def _stop_process(self) -> None:
        process = self._process
        if process is None:
            return

        if process.is_alive():
            process.terminate()
            process.join(timeout=2)
            if process.is_alive():
                process.kill()
                process.join(timeout=2)

        self._process = None

