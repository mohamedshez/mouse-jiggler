from __future__ import annotations

import logging
import math
import os
import shutil
import subprocess
import sys
import threading
from random import randint
from time import sleep
from typing import List, Optional, Tuple

import pyautogui

from .config import (
    PATTERN_CIRCLE,
    PATTERN_NUDGE,
    PATTERN_RANDOM,
    PATTERN_SIDE_TO_SIDE,
    PATTERN_UP_AND_DOWN,
    PATTERN_ZIGZAG,
    AppConfig,
)

LOGGER = logging.getLogger(__name__)

# Allow motion/keypress even if the cursor reaches a corner.
pyautogui.FAILSAFE = False


def _random_coordinate(limit: int, margin: int) -> int:
    """Return a random coordinate that stays away from screen edges when possible."""
    max_index = max(0, limit - 1)
    lower_bound = min(margin, max_index)
    upper_bound = max(lower_bound, max_index - margin)
    return randint(lower_bound, upper_bound)


def _clamp_coordinate(value: float, limit: int, margin: int) -> int:
    """Keep a coordinate on screen and away from the edges when possible."""
    max_index = max(0, limit - 1)
    lower_bound = min(margin, max_index)
    upper_bound = max(lower_bound, max_index - margin)
    return int(min(max(round(value), lower_bound), upper_bound))


CIRCLE_SEGMENTS = 12


def build_pattern_path(
    pattern: str,
    start: Tuple[int, int],
    screen_size: Tuple[int, int],
    margin: int,
    size: int,
) -> List[Tuple[int, int]]:
    """Return the points the mouse visits in one cycle of ``pattern``.

    Shaped patterns are drawn around ``start`` and finish back on it, so the
    pointer does not drift across the screen. ``size`` is how far, in pixels,
    the pointer travels away from the start.
    """
    screen_width, screen_height = screen_size
    if pattern == PATTERN_RANDOM:
        return [(_random_coordinate(screen_width, margin), _random_coordinate(screen_height, margin))]

    x, y = start
    if pattern == PATTERN_NUDGE:
        offsets = [(size, 0)]
    elif pattern == PATTERN_SIDE_TO_SIDE:
        offsets = [(-size, 0), (size, 0), (-size, 0), (size, 0)]
    elif pattern == PATTERN_UP_AND_DOWN:
        offsets = [(0, -size), (0, size), (0, -size), (0, size)]
    elif pattern == PATTERN_ZIGZAG:
        offsets = [(-size / 2, -size), (0, size), (size / 2, -size), (size, size)]
    elif pattern == PATTERN_CIRCLE:
        offsets = [
            (size * math.cos(angle) - size, size * math.sin(angle))
            for angle in (2 * math.pi * step / CIRCLE_SEGMENTS for step in range(1, CIRCLE_SEGMENTS))
        ]
    else:
        offsets = []

    offsets.append((0, 0))
    return [
        (_clamp_coordinate(x + dx, screen_width, margin), _clamp_coordinate(y + dy, screen_height, margin))
        for dx, dy in offsets
    ]


def _stroke_duration(pattern: str, move_duration: float) -> float:
    """Seconds spent on each point of the path.

    A circle is one stroke made of many short segments; every other pattern
    spends the full stroke time on each point.
    """
    if pattern == PATTERN_CIRCLE:
        return move_duration / CIRCLE_SEGMENTS
    return move_duration


def run_jiggler(config: AppConfig, stop_event: Optional[threading.Event] = None) -> None:
    """Background worker that keeps the machine active until ``stop_event`` is set.

    One cycle consists of the mouse movement pattern, optional keyboard
    activity, and then a single wait for ``config.pause_seconds`` before the
    next cycle.

    It runs as a thread inside the app rather than as a separate process: on
    macOS every extra process of an app bundle shows up as another Dock icon.
    """
    pyautogui.FAILSAFE = False
    screen_size = pyautogui.size()

    def stopped() -> bool:
        return stop_event is not None and stop_event.is_set()

    while not stopped():
        if config.pattern == PATTERN_RANDOM:
            start = (0, 0)
        else:
            start = tuple(pyautogui.position())
        path = build_pattern_path(config.pattern, start, screen_size, config.margin, config.movement_size)
        duration = _stroke_duration(config.pattern, config.move_duration)

        for x_coord, y_coord in path:
            if stopped():
                return
            if config.pattern == PATTERN_RANDOM:
                pyautogui.moveTo(x_coord, y_coord, duration)
            else:
                # Skip PyAutoGUI's pause between calls so the strokes join up.
                pyautogui.moveTo(x_coord, y_coord, duration, _pause=False)

        if config.use_keyboard_nudge and not stopped():
            for key in config.key_sequence:
                pyautogui.press(key)

        if stop_event is None:
            sleep(config.pause_seconds)
        elif stop_event.wait(config.pause_seconds):
            return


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
    """Start and stop the background jiggler thread."""

    def __init__(self, config: AppConfig, keep_awake_manager: Optional[KeepAwakeManager] = None) -> None:
        self._config = config
        self._keep_awake_manager = keep_awake_manager or KeepAwakeManager()
        self._thread: Optional[threading.Thread] = None
        self._stop_event: Optional[threading.Event] = None

    @property
    def is_running(self) -> bool:
        if self._thread is not None and not self._thread.is_alive():
            self._thread = None
            self._stop_event = None
        return self._thread is not None

    @property
    def config(self) -> AppConfig:
        return self._config

    def start(self, config: Optional[AppConfig] = None) -> bool:
        if self.is_running:
            return False

        if config is not None:
            self._config = config

        LOGGER.info("Starting the jiggler")
        stop_event = threading.Event()
        # A daemon thread ends with the app, so a crash or force-quit cannot leave it running.
        thread = threading.Thread(
            target=run_jiggler,
            args=(self._config, stop_event),
            name="mouse-jiggler",
            daemon=True,
        )
        thread.start()

        self._thread = thread
        self._stop_event = stop_event
        self._keep_awake_manager.start(os.getpid())
        LOGGER.info("Jiggler started")
        return True

    def stop(self) -> None:
        thread, stop_event = self._thread, self._stop_event
        self._thread = None
        self._stop_event = None

        if stop_event is not None:
            stop_event.set()
        if thread is not None and thread.is_alive():
            # The thread notices the event between strokes; it may be finishing one.
            thread.join(timeout=2)

        self._keep_awake_manager.stop()
