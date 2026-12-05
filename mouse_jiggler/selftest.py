"""End-to-end self-test of the real app, used by the release build.

Run as ``MouseJiggler --self-test report.json [--require-movement]``. It opens
the real window, starts and stops every movement preset, and records for each
one whether the pointer actually moved and how many processes the app is
using. The result is written to the report file because a windowed app has no
console to print to. The exit code is 0 when every check passed.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import List

import pyautogui

from .activity import JigglerService
from .config import AppConfig
from .preferences import PreferenceStore

SECONDS_PER_PRESET = 3.0
SAMPLE_INTERVAL_SECONDS = 0.02


def count_app_processes() -> int:
    """Count processes of this program.

    Windows counts this process too; ``pgrep`` leaves out its own ancestors.
    Either way the number must not change when the jiggler starts or stops.
    """
    executable = Path(sys.executable)
    if sys.platform == "win32":
        result = subprocess.run(
            ["tasklist", "/FI", f"IMAGENAME eq {executable.name}", "/FO", "CSV", "/NH"],
            capture_output=True,
            text=True,
            check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        return sum(1 for line in result.stdout.splitlines() if executable.name.lower() in line.lower())

    result = subprocess.run(["pgrep", "-f", str(executable)], capture_output=True, text=True, check=False)
    return len(result.stdout.split())


def run_self_test(report_path: Path, require_movement: bool) -> int:
    # Imported here so the normal app start does not depend on this module.
    from .ui import MouseJigglerApp

    worker_errors: List[str] = []
    threading.excepthook = lambda args: worker_errors.append(repr(args.exc_value))

    report = {
        "platform": sys.platform,
        "frozen": bool(getattr(sys, "frozen", False)),
        "require_movement": require_movement,
        "processes_at_start": count_app_processes(),
        "presets": [],
        "failures": [],
    }

    with TemporaryDirectory() as temp_dir:
        config = AppConfig()
        service = JigglerService(config)
        app = MouseJigglerApp(config, service, PreferenceStore(Path(temp_dir) / "settings.json"))
        root = app._root

        for preset in config.activity_presets:
            app._load_preset(preset.name)
            app._pause_seconds.set("1")
            app._use_keyboard_nudge.set(False)
            root.update()

            positions = {tuple(pyautogui.position())}
            app.start()
            processes_while_running = count_app_processes()
            deadline = time.monotonic() + SECONDS_PER_PRESET
            while time.monotonic() < deadline:
                root.update()
                positions.add(tuple(pyautogui.position()))
                time.sleep(SAMPLE_INTERVAL_SECONDS)

            status_while_running = app._status_text.get()
            app.stop()
            root.update()

            entry = {
                "preset": preset.name,
                "pattern": preset.pattern,
                "status_while_running": status_while_running,
                "pointer_moved": len(positions) > 1,
                "distinct_positions": len(positions),
                "processes_while_running": processes_while_running,
                "processes_after_stop": count_app_processes(),
                "running_after_stop": service.is_running,
            }
            report["presets"].append(entry)

            if status_while_running != "Running":
                report["failures"].append(f"{preset.name}: status was {status_while_running!r} after Start")
            if entry["running_after_stop"]:
                report["failures"].append(f"{preset.name}: still running after Stop")
            if entry["processes_while_running"] != report["processes_at_start"]:
                report["failures"].append(
                    f"{preset.name}: Start changed the process count from "
                    f"{report['processes_at_start']} to {entry['processes_while_running']}"
                )
            if entry["processes_after_stop"] != report["processes_at_start"]:
                report["failures"].append(f"{preset.name}: process count after Stop is {entry['processes_after_stop']}")
            if require_movement and not entry["pointer_moved"]:
                report["failures"].append(f"{preset.name}: the pointer did not move")

        app.close()

    report["worker_errors"] = worker_errors
    if worker_errors:
        report["failures"].append(f"worker errors: {worker_errors}")
    report["passed"] = not report["failures"]

    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return 0 if report["passed"] else 1


def main(arguments: List[str]) -> int:
    """Handle ``--self-test <report path> [--require-movement]``."""
    position = arguments.index("--self-test")
    report_path = Path(arguments[position + 1]) if len(arguments) > position + 1 else Path("self-test-report.json")
    try:
        return run_self_test(report_path, require_movement="--require-movement" in arguments)
    except Exception as exc:  # report the crash instead of failing silently in a windowed app
        report_path.write_text(json.dumps({"passed": False, "failures": [f"crashed: {exc!r}"]}, indent=2), encoding="utf-8")
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
