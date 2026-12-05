## Mouse Jiggler 2.1.1

Ready-to-run apps for Windows and Mac. No Python install is needed.

### Fixed in 2.1.1

- If the app was force-quit or crashed while running, the mouse kept moving in the background. The jiggler now stops by itself when the app is gone.
- On a Mac, quitting from the menu bar or the Dock now stops the jiggler cleanly.
- Corrected the Mac install steps below for current macOS versions.

### Install on Windows

1. Download the `MouseJiggler-...-windows-x64.zip` file below.
2. Right-click the zip and choose **Extract All**.
3. Open the `MouseJiggler` folder and run `MouseJiggler.exe`. Keep the `_internal` folder next to it.

The app is not code-signed, so Windows SmartScreen may show a warning the first time. Choose **More info**, then **Run anyway**.

### Install on a Mac (Apple Silicon)

1. Download the `MouseJiggler-...-macos-arm64.zip` file below and double-click it to unzip.
2. Move `MouseJiggler.app` to your Applications folder.
3. The app is not signed by Apple, so macOS blocks it the first time. Click **Done** on the warning, open **System Settings > Privacy & Security**, scroll to the Security section and click **Open Anyway** next to MouseJiggler. Or run `xattr -dr com.apple.quarantine /Applications/MouseJiggler.app` in Terminal once.
4. When you click Start, macOS asks for **Accessibility** permission. Allow it in **System Settings > Privacy & Security > Accessibility**, otherwise the mouse will not move.

This build is for Macs with an Apple chip (M1 or newer). It does not run on Intel Macs.

### In 2.1

- **Mac app** alongside the Windows build.
- **Movement presets:** `Balanced`, `Subtle`, `Zig-zag`, `Side to side`, `Up and down` and `Circle`.
- **Simpler window:** status, Start, Stop and the movement picker, with everything else under **Advanced settings**.
- **Sliders** with a box beside each for typing an exact value.
- Settings are no longer cut off on Windows: the window grows to fit, and scrolls when the screen is too small.
