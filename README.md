# Mouse Jiggler

## Description

> This application keeps your computer active by moving the mouse cursor at intervals, preventing sleep mode and maintaining activity for apps like Microsoft Teams. It has a user-friendly interface with start/stop buttons for easy control, ensuring your computer stays awake and connected.

## Features
- Start/Stop Mouse Jiggler: Easily start or stop the mouse jiggling process using the provided buttons on the user interface.
- Status Indicator: Visual indication of the jiggler's status with a color-coded circle (green for active, red for inactive).
- Notification Window: Displays informational messages when the jiggler is already running or not running.
- Safe Close: Ensures the jiggler process is terminated safely when closing the application.
- Logging: Logs important events and errors for debugging and monitoring purposes.
- Cross-Platform: Works on multiple operating systems, including macOS.

## Dependencies
- Python: The application is written in Python and requires the Python interpreter to run.
- PyAutoGUI: Used for controlling the mouse and keyboard.
- Pillow: Used for creating and manipulating images.

## Steps to install:

1) If you don't already have it installed, install the `python` interpreter from [python.org](https://www.python.org/downloads/)
2) Install the dependencies by running the following command in the terminal:

```bash
pip install -r requirements.txt
```

Run the app by executing the following command in the terminal:

```bash
python main.py
```

## How to use
- Start the mouse jiggler by clicking the `Start` button.
- Stop the mouse jiggler by clicking the `Stop` button.
- Close the app by clicking the close button `[X]` on the window.

## License
This project is licensed under the MIT License by the original author - see the [LICENSE](LICENSE) file for details.
Free to use, modify, contribute and distribute.

## Limitations and known bugs
### Limitations
- Limited Customization: Users cannot customize the frequency or distance of the mouse movement or the specific keys pressed beyond the default settings.
- Operating System Compatibility: While the app is cross-platform, some features may not work as intended on all operating systems, especially older versions.

### Known Bugs
- Background Process Issue: When the application is manually killed from the window or app icon, the jiggler process may continue running in the background. This issue will be addressed in the next release version.
- Notification Delay: Occasionally, the notification window may not update immediately when the jiggler is started or stopped, leading to confusion about the current status.
- Logging Errors: Some events may not be logged correctly, making it difficult to diagnose issues during debugging.
- Keyboard Interaction Limitations: The application simulates keyboard inputs (pressing 'B' and 'Backspace' every 5 seconds), but this may interfere with other applications that require keyboard focus, leading to unintended behavior.
