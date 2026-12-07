# 🖱️ Mouse Jiggler

Moves the mouse so your computer stays awake and apps such as Microsoft Teams stay active. Press Start. Press Stop.

![Python 3.12](https://img.shields.io/badge/Python-3.12-3178c6?style=flat-square&labelColor=333333&logo=python&logoColor=white)
![PyAutoGUI 0.9](https://img.shields.io/badge/PyAutoGUI-0.9-3178c6?style=flat-square&labelColor=333333)
![Pillow 11](https://img.shields.io/badge/Pillow-11-3178c6?style=flat-square&labelColor=333333)

[![Download for Windows](https://img.shields.io/badge/Download-Windows-0078d4?style=for-the-badge)](https://github.com/mohamedshez/mouse-jiggler/releases/latest) [![Download for Mac](https://img.shields.io/badge/Download-Mac_(Apple_chip)-333333?style=for-the-badge&logo=apple)](https://github.com/mohamedshez/mouse-jiggler/releases/latest)

## Pick a move

```text
   BALANCED             SUBTLE              ZIG-ZAG

  ·        ➤                                 /\  /\  /\
     `·.  /               ·➤·               /  \/  \/  ➤
        `·

  every 15 s           every 30 s           every 5 s
  glides to a          a tiny nudge         fast, up
  random spot          and back             and down


  SIDE TO SIDE         UP AND DOWN          CIRCLE

                           ▲                  .-''-.
  ◄────────────►           │                 /      \
                           │                 \      ➤
                           ▼                  '-..-'

  every 5 s            every 5 s            every 10 s
  sweeps left          sweeps up            draws a
  and right            and down             smooth circle
```

`Balanced` is the default. Every other movement is drawn around wherever the pointer already is and finishes back on that spot.

| <kbd>Enter</kbd> | <kbd>Esc</kbd> | <kbd>Ctrl</kbd> <kbd>Q</kbd> or <kbd>⌘</kbd> <kbd>Q</kbd> |
| :---: | :---: | :---: |
| Start | Stop | Close |

## Install

You do not need Python. Get the zip for your computer from the [latest release](https://github.com/mohamedshez/mouse-jiggler/releases/latest).

<table>
<tr><th width="50%">🪟 Windows</th><th width="50%">🍎 Mac (M1 or newer)</th></tr>
<tr>
<td valign="top">

1. Download `MouseJiggler-<version>-windows-x64.zip`.
2. Right-click it and choose **Extract All**.
3. In the `MouseJiggler` folder, run `MouseJiggler.exe`. Keep the `_internal` folder next to it.

**SmartScreen warning?** The app is not code-signed. Choose **More info**, then **Run anyway**.

</td>
<td valign="top">

1. Download `MouseJiggler-<version>-macos-arm64.zip` and unzip it.
2. Move `MouseJiggler.app` to Applications and open it.
3. macOS blocks it, because it is not signed by Apple. Click **Done**, then **Open Anyway** in **System Settings > Privacy & Security**.
4. Click Start and allow **Accessibility** when asked, or the mouse will not move.

</td>
</tr>
</table>

On a Mac you can also clear the block in Terminal, once:

```bash
xattr -dr com.apple.quarantine /Applications/MouseJiggler.app
```

On an Intel Mac, [run it from source](#run-it-from-source).

## Fine-tune it

Open `Advanced settings`. Each number has a slider and a box for an exact value. Stop the jiggler first, because settings lock while it runs.

| Setting | What it changes |
| --- | --- |
| `Repeat every` | Seconds between movements |
| `Movement size` | How far the pointer travels, in pixels. Not used by `Balanced`. |
| `Time per stroke` | Seconds per stroke, so lower is faster. For `Circle`, the whole circle. |
| `Keep from edges` | How close to the screen edges it may go, in pixels |
| `Also tap the Shift key` | Helps with stricter idle checks. Nothing is typed into your apps. |
| `Theme` | `Auto` (follows your system), `Light` or `Dark` |
| `Reset` | Back to `Balanced` |

Choosing a movement loads its recommended values. Your window size and settings are remembered, in `%APPDATA%\Mouse Jiggler\settings.json` on Windows and `~/Library/Application Support/Mouse Jiggler/settings.json` on a Mac.

**Good to know**

- The status panel shows whether it is running, for how long, and what it is doing.
- While it runs, it also asks Windows or macOS not to sleep. Closing the laptop lid still puts it to sleep.
- Closing the app stops the jiggling.

## Run it from source

Releases are built with [Python](https://www.python.org/downloads/) 3.12. The app uses PyAutoGUI to move the mouse and Pillow for images.

```bash
git clone https://github.com/mohamedshez/mouse-jiggler.git
cd mouse-jiggler
python3 -m venv venv
. venv/bin/activate
pip install -r requirements.txt
python main.py
```

On Windows, use `python -m venv venv` and `venv\Scripts\activate` for the third and fourth lines. Once it is set up on a Mac, `./run_mj.sh` also starts the app.

<details>
<summary><b>Test, build and release</b></summary>

```bash
python -m unittest discover -s tests -v
```

- Windows: run `build_windows.bat`. The app is written to `dist\MouseJiggler\MouseJiggler.exe`.
- Mac: run `./build_macos.sh`. The app is written to `dist/MouseJiggler.app`. An app you build on your own Mac opens without the Apple warning.

Releases are built by GitHub Actions: pushing a version tag such as `v2.1.2` runs `.github/workflows/release.yml`, which tests, builds, zips and publishes both apps.

Before anything is published, each packaged app tests itself: it starts and stops every movement in the real window and checks that the pointer moved (on Windows) and that no extra processes were started. You can run the same check with `MouseJiggler --self-test report.json`.

</details>

<details>
<summary><b>Inside the mouse</b></summary>

| Path | What it is |
| --- | --- |
| `main.py` | Starts the app |
| `mouse_jiggler/activity.py` | Movement patterns, the background process and keep-awake logic |
| `mouse_jiggler/config.py` | The settings and their limits |
| `mouse_jiggler/ui.py`, `theme.py` | The window and its light and dark themes |
| `mouse_jiggler/preferences.py` | Saved settings |
| `mouse_jiggler/selftest.py` | The check each packaged app runs on itself |
| `tests/` | The unit tests |

</details>

[Release notes](RELEASE_NOTES.md) · Licensed under the MIT License by the original author, see [LICENSE](LICENSE). Free to use, modify, contribute and distribute.
