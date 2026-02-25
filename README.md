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

## How to use
- Start the mouse jiggler by clicking the `Start` button.
- Stop the mouse jiggler by clicking the `Stop` button.
- Close the app by clicking the close button `[X]` on the window.

## License
This project is licensed under the MIT License by the original author - see the [LICENSE](LICENSE) file for details.
Free to use, modify, contribute and distribute.