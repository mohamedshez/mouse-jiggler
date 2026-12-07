<div align="center">

<img src="assets/mouse-icon.ico" alt="Mouse Jiggler logo" width="88">

# Mouse Jiggler

**Keeps your computer awake by moving the mouse for you.**

### [⬇️ Download for Windows or Mac](https://github.com/mohamedshez/mouse-jiggler/releases/latest)

[How to use](#how-to-use) · [Run from source](#run-it-from-source) · [What is in this repository](#what-is-in-this-repository) · [Release notes](RELEASE_NOTES.md)

![Python 3.12](https://img.shields.io/badge/Python-3.12-3178c6?logo=python&logoColor=white)
![Windows x64](https://img.shields.io/badge/Windows-x64-3178c6)
![macOS Apple silicon](https://img.shields.io/badge/macOS-Apple_silicon-121619?logo=apple)

</div>

Mouse Jiggler moves the cursor at intervals, which stops your computer going to sleep and keeps apps such as Microsoft Teams active. You start and stop it with a button.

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

## Run it from source

You need [Python](https://www.python.org/downloads/); releases are built with Python 3.12. The app uses PyAutoGUI to move the mouse and Pillow for images.

On a Mac:

```bash
git clone https://github.com/mohamedshez/mouse-jiggler.git
cd mouse-jiggler
python3 -m venv venv
. venv/bin/activate
pip install -r requirements.txt
python main.py
```

On Windows, use `python -m venv venv` and `venv\Scripts\activate` for the third and fourth lines. Once it is set up on a Mac, `./run_mj.sh` also starts the app.

## Check your changes

```bash
python -m unittest discover -s tests -v
```

### Build the apps yourself

- Windows: run `build_windows.bat`. The app is written to `dist\MouseJiggler\MouseJiggler.exe`.
- Mac: run `./build_macos.sh`. The app is written to `dist/MouseJiggler.app`. An app you build on your own Mac opens without the Apple warning.

Releases are built by GitHub Actions: pushing a version tag such as `v2.1.2` runs `.github/workflows/release.yml`, which tests, builds, zips and publishes both apps.

Before anything is published, each packaged app tests itself: it starts and stops every movement in the real window and checks that the pointer moved (on Windows) and that no extra processes were started. You can run the same check with `MouseJiggler --self-test report.json`.

## If something goes wrong

| Problem | Fix |
| --- | --- |
| The mouse does not move on a Mac | Allow the app in **System Settings > Privacy & Security > Accessibility**. |
| macOS blocks the app | Click **Open Anyway** in **System Settings > Privacy & Security**. |
| Windows shows a SmartScreen warning | Choose **More info**, then **Run anyway**. |
| The Windows app does not start | Extract the whole zip and keep the `_internal` folder next to `MouseJiggler.exe`. |
| The laptop sleeps when you close the lid | This is expected. The app does not override the lid. |

## What is in this repository

| Path | What it is |
| --- | --- |
| `main.py` | Starts the app. |
| `mouse_jiggler/config.py` | The app's settings and their limits. |
| `mouse_jiggler/activity.py` | Movement patterns, the background process and keep-awake logic. |
| `mouse_jiggler/ui.py`, `theme.py` | The window and its light and dark themes. |
| `mouse_jiggler/preferences.py` | Saved settings. |
| `mouse_jiggler/selftest.py` | The check each packaged app runs on itself. |
| `tests/` | The unit tests. |
| `build_macos.sh`, `build_windows.bat` | Build the apps. |
| `.github/workflows/release.yml` | Tests, builds and publishes releases. |

## License

This project is licensed under the MIT License by the original author - see the [LICENSE](LICENSE) file for details.
Free to use, modify, contribute and distribute.
