# Mouse Jiggler

## Description

> This application keeps your computer active by moving the mouse cursor at intervals, preventing sleep mode and maintaining activity for apps like Microsoft Teams. It has a user-friendly interface with start/stop buttons for easy control, ensuring your computer stays awake and connected.

## Features
- Start/Stop Controls: Easily start or stop the mouse jiggling process using clear action buttons.
- Presets and Quick Settings: Pick from `Gentle`, `Balanced`, or `Active`, then fine-tune timing, move duration, and edge margin.
- Live Status Panel: See whether the jiggler is running, how long it has been active, and what it is currently doing.
- Keyboard Activity Toggle: Optionally add keyboard nudges for stricter idle detection, or keep the app mouse-only.
- Appearance Modes: Choose `Auto`, `Light`, or `Dark`. In `Auto`, the app follows the system theme on macOS and Windows.
- Saved Preferences: The app remembers your window size, selected preset, custom settings, keyboard toggle, and appearance mode between runs.
- Safe Close: Ensures the jiggler process is terminated safely when closing the application.
- Logging: Logs important events and errors for debugging and monitoring purposes.
- Windows Sleep Prevention: When the jiggler is running on Windows, the app asks Windows to keep the system and display awake until you stop it or close the app.
- macOS Sleep Prevention: When the jiggler is running on macOS, the app starts the built-in `caffeinate` helper so idle power-saving sleep does not stop the application.
- Cross-Platform: Works on Windows and macOS. A ready-to-run Windows `.exe` is published with each release.

## Project structure

The codebase is organized into small modules so it is easier to read and configure:

- `main.py` – lightweight entrypoint that wires the app together.
- `mouse_jiggler/config.py` – central application settings.
- `mouse_jiggler/activity.py` – background process and macOS keep-awake logic.
- `mouse_jiggler/ui.py` – Tkinter user interface.

## Windows download

You do not need Python to run the app on Windows.

1. Open the [latest release](https://github.com/mohamedshez/mouse-jiggler/releases/latest) and download `MouseJiggler-<version>-windows-x64.zip`.
2. Right-click the zip and choose **Extract All**.
3. Open the `MouseJiggler` folder and run `MouseJiggler.exe`. Keep the `_internal` folder next to it.

The app is not code-signed, so Windows SmartScreen may show a warning the first time. Choose **More info**, then **Run anyway**.

Settings are saved in `%APPDATA%\Mouse Jiggler\settings.json`.

### Build the Windows app yourself

On a Windows machine with Python installed, run `build_windows.bat`. The app is written to `dist\MouseJiggler\MouseJiggler.exe`.

Releases are built by GitHub Actions: pushing a version tag such as `v2.0.0` runs `.github/workflows/windows-release.yml`, which tests, builds, zips and publishes the release.

## Dependencies
- Python: The application is written in Python and requires the Python interpreter to run.
- PyAutoGUI: Used for controlling the mouse and keyboard.
- Pillow: Used for creating and manipulating images.

## Steps to install:

1) If you don't already have it installed, install the `python` interpreter from [python.org](https://www.python.org/downloads/)
2) Install the dependencies by running the following command in the terminal:

```bash
pip install -r requirements.txt
deactivate
rm -rf venv     
python -m venv venv
. venv/bin/activate
pip install -r requirements.txt --no-cache-dir
```

Run the app by executing the following command in the terminal:

```bash
python main.py
```

Or use the helper script:

```bash
./run_mj.sh
```

## Run tests

```bash
python -m unittest discover -s tests -v
```

## How to use

### UI quick guide

- The `Start`, `Stop`, and `Reset to default` buttons are in the **Controls** section.
- Use the `View` switch to choose `Simple` or `Advanced`.
- `Simple` shows just the basics: Start, Stop, and `How active?`.
- `Advanced` shows the extra options like theme, timing, edge distance, key presses, and `Reset`.
- Click `Start` to turn the jiggler **on**.
- Click `Stop` to turn the jiggler **off**.
- When it is running, the status changes to `Running` and the app shows how long it has been active.
- When it is stopped, the status changes to `Stopped` and you can edit the settings again.
- Use the `Theme` dropdown in **Settings** to choose `Auto`, `Light`, or `Dark`.
- In `Auto`, the app follows the current macOS system appearance and updates while the app is open.

### Recommended defaults

- The default preset is `Balanced`.
- `Repeat every` is `15` seconds by default.
- `Mouse move length per nudge` is `0.25` seconds by default.
- The `0.25` value is **not** how often it runs. It only controls how long each mouse movement animation lasts.
- Preset timing defaults are:
  - `Active` = `10` seconds
  - `Balanced` = `15` seconds
  - `Gentle` = `30` seconds
- One activity cycle means: move the mouse, optionally send the keyboard activity, then wait the chosen number of seconds before repeating.

### Basic steps

- Choose a preset that matches how active you want the app to be.
- Choose an appearance mode if you do not want the app to follow the system theme automatically.
- Optionally tweak `Repeat every`, `Mouse move time`, `Keep away from screen edges`, or `Press keys too`.
- Click `Start` to begin.
- Click `Stop` to pause the jiggler and unlock the settings again.
- Use `Reset to default` to quickly get back to the recommended settings.
- Keyboard shortcuts: `Enter` starts, `Esc` stops, and `Command/Ctrl + Q` closes the app.
- On macOS, starting the jiggler also prevents idle sleep until you stop it or close the app. This does not override manually forcing sleep or closing the laptop lid.
- Your last-used window size and settings are saved automatically when you close the app.

## License
This project is licensed under the MIT License by the original author - see the [LICENSE](LICENSE) file for details.
Free to use, modify, contribute and distribute.