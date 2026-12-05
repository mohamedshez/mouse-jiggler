# Mouse Jiggler

## Description

> This application keeps your computer active by moving the mouse cursor at intervals, preventing sleep mode and maintaining activity for apps like Microsoft Teams. It has a user-friendly interface with start/stop buttons for easy control, ensuring your computer stays awake and connected.

## Features
- Ready-to-run apps: Download `MouseJiggler.exe` for Windows or `MouseJiggler.app` for Mac from the releases page. No Python needed.
- Movement presets: Pick how the mouse moves. `Balanced`, `Subtle`, `Zig-zag`, `Side to side`, `Up and down`, or `Circle`.
- Simple main view: Status, `Start`, `Stop` and the movement picker. Everything else is tucked under `Advanced settings`.
- Sliders: Fine-tune timing, movement size, speed and edge distance with sliders, or type an exact value in the box beside each one.
- Live Status Panel: See whether the jiggler is running, how long it has been active, and what it is currently doing.
- Keyboard Activity Toggle: Optionally tap the Shift key for stricter idle detection, or keep the app mouse-only. Nothing is ever typed.
- Appearance Modes: Choose `Auto`, `Light`, or `Dark`. In `Auto`, the app follows the system theme on macOS and Windows.
- Saved Preferences: The app remembers your window size, movement, custom settings, keyboard toggle, and appearance mode between runs.
- Sleep Prevention: While the jiggler runs, the app asks Windows or macOS not to sleep. This does not override closing the laptop lid.
- Safe Close: The jiggler process is stopped when you close the app.

## Project structure

The codebase is organized into small modules so it is easier to read and configure:

- `main.py` – lightweight entrypoint that wires the app together.
- `mouse_jiggler/config.py` – central application settings.
- `mouse_jiggler/activity.py` – movement patterns, background process and keep-awake logic.
- `mouse_jiggler/ui.py` – Tkinter user interface.

## Download

You do not need Python to run the app. Open the [latest release](https://github.com/mohamedshez/mouse-jiggler/releases/latest) and pick the file for your computer.

### Windows

1. Download `MouseJiggler-<version>-windows-x64.zip`.
2. Right-click the zip and choose **Extract All**.
3. Open the `MouseJiggler` folder and run `MouseJiggler.exe`. Keep the `_internal` folder next to it.

The app is not code-signed, so Windows SmartScreen may show a warning the first time. Choose **More info**, then **Run anyway**.

Settings are saved in `%APPDATA%\Mouse Jiggler\settings.json`.

### Mac (Apple Silicon)

1. Download `MouseJiggler-<version>-macos-arm64.zip` and double-click it to unzip.
2. Move `MouseJiggler.app` to your Applications folder.
3. The app is not signed by Apple, so macOS blocks it the first time. Click **Done** on the warning, open **System Settings > Privacy & Security**, scroll to the Security section and click **Open Anyway** next to MouseJiggler. Or run `xattr -dr com.apple.quarantine /Applications/MouseJiggler.app` in Terminal once.
4. When you click Start, macOS asks for **Accessibility** permission. Allow it in **System Settings > Privacy & Security > Accessibility**, otherwise the mouse will not move.

This build is for Macs with an Apple chip (M1 or newer). On an Intel Mac, run from source as described below.

Settings are saved in `~/Library/Application Support/Mouse Jiggler/settings.json`.

### Build the apps yourself

- Windows: run `build_windows.bat`. The app is written to `dist\MouseJiggler\MouseJiggler.exe`.
- Mac: run `./build_macos.sh`. The app is written to `dist/MouseJiggler.app`. An app you build on your own Mac opens without the Apple warning.

Releases are built by GitHub Actions: pushing a version tag such as `v2.1.2` runs `.github/workflows/release.yml`, which tests, builds, zips and publishes both apps.

Before anything is published, each packaged app tests itself: it starts and stops every movement in the real window and checks that the pointer moved (on Windows) and that no extra processes were started. You can run the same check with `MouseJiggler --self-test report.json`.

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

1. Pick a movement from the list. A short description appears underneath.
2. Click `Start`. The status changes to `Running` and shows how long it has been active.
3. Click `Stop` to turn it off. Settings unlock again once it is stopped.

Keyboard shortcuts: `Enter` starts, `Esc` stops, and `Ctrl + Q` (`Command + Q` on Mac) closes the app.

### Movements

| Movement | What the mouse does | Repeats every |
| --- | --- | --- |
| `Balanced` (default) | Glides to a random spot on the screen | 15 seconds |
| `Subtle` | A tiny nudge and back, barely noticeable | 30 seconds |
| `Zig-zag` | A fast zig-zag up and down | 5 seconds |
| `Side to side` | Sweeps left and right | 5 seconds |
| `Up and down` | Sweeps up and down | 5 seconds |
| `Circle` | Draws a smooth circle | 10 seconds |

Every movement except `Balanced` is drawn around wherever the pointer already is and finishes back on that spot.

### Advanced settings

Click `Advanced settings` to show them. Each one has a slider and a box for typing an exact value.

- `Repeat every`: seconds to wait between movements.
- `Movement size`: how far the pointer travels from where it started, in pixels. Not used by `Balanced`.
- `Time per stroke`: seconds spent on each stroke of the movement. Lower is faster. For `Circle` it is the time for the whole circle.
- `Keep from edges`: how close to the screen edges the pointer may go, in pixels.
- `Also tap the Shift key`: taps Shift after each movement. This helps with stricter idle checks, and nothing is typed into your apps.
- `Theme`: `Auto`, `Light` or `Dark`.
- `Reset`: returns everything to the `Balanced` movement.

Choosing a movement loads its recommended values into the sliders; adjust them afterwards if you like. Your window size and settings are saved when you close the app.

## License
This project is licensed under the MIT License by the original author - see the [LICENSE](LICENSE) file for details.
Free to use, modify, contribute and distribute.