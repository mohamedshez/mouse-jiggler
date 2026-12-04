## Mouse Jiggler 2.1

Ready-to-run apps for Windows and Mac. No Python install is needed.

### Install on Windows

1. Download the `MouseJiggler-...-windows-x64.zip` file below.
2. Right-click the zip and choose **Extract All**.
3. Open the `MouseJiggler` folder and run `MouseJiggler.exe`. Keep the `_internal` folder next to it.

The app is not code-signed, so Windows SmartScreen may show a warning the first time. Choose **More info**, then **Run anyway**.

### Install on a Mac (Apple Silicon)

1. Download the `MouseJiggler-...-macos-arm64.zip` file below and double-click it to unzip.
2. Move `MouseJiggler.app` to your Applications folder.
3. The app is not signed by Apple, so the first time right-click it and choose **Open**, then **Open** again. If macOS still refuses, go to **System Settings > Privacy & Security** and choose **Open Anyway**.
4. When you click Start, macOS asks for **Accessibility** permission. Allow it in **System Settings > Privacy & Security > Accessibility**, otherwise the mouse will not move.

This build is for Macs with an Apple chip (M1 or newer). It does not run on Intel Macs.

### New

- **Mac app.** `MouseJiggler.app` is now published alongside the Windows build.
- **Movement presets.** Choose how the mouse moves:
  - `Balanced` glides to a random spot every 15 seconds.
  - `Subtle` gives a tiny nudge every 30 seconds.
  - `Zig-zag` draws a fast zig-zag up and down every 5 seconds.
  - `Side to side` sweeps left and right every 5 seconds.
  - `Up and down` sweeps up and down every 5 seconds.
  - `Circle` draws a smooth circle every 10 seconds.
- **Simpler window.** The main view is now just the status, Start, Stop and the movement picker. Everything else is under **Advanced settings**.
- **Sliders.** Advanced settings use sliders, each with a box beside it for typing an exact value.

### Fixed

- Settings were cut off at the bottom of the window on Windows with no way to reach them. The window now grows to fit, and scrolls when the screen is too small.
- Drop-downs and number boxes used tiny text on Windows.
- The header said "Keeps your Mac awake" on Windows.
