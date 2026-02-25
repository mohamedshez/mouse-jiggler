import os
import logging
import tkinter as tk
import pyautogui
import multiprocessing
from time import sleep
from random import randint
from functools import partial
from PIL import Image, ImageDraw, ImageTk

# Keep PyAutoGUI fail-safe enabled (recommended)
pyautogui.FAILSAFE = True

# Safety margin to avoid screen corners/edges
MARGIN = 50

# Get the absolute path to the icon file
icon_path = os.path.join(os.path.dirname(__file__), 'assets', 'mouse-icon.ico')

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Get monitor dimensions
monitor_width, monitor_height = pyautogui.size()

# Global process placeholder
process = None

def info(message: str) -> None:
    """Create a notification window and display the given message."""
    info_window = tk.Tk()
    info_window.title("Info")
    info_window.iconbitmap(icon_path)
    info_window.geometry("300x200")
    info_label = tk.Label(info_window, text=message)
    info_label.place(x=50, y=50)
    info_window.mainloop()

def jiggle() -> None:
    """Function to jiggle the mouse."""
    while True:
        # Stay away from the edges to avoid (0, 0) and other corners
        x = randint(MARGIN, max(MARGIN + 1, monitor_width - MARGIN))
        y = randint(MARGIN, max(MARGIN + 1, monitor_height - MARGIN))
        pyautogui.moveTo(x, y, 0.25)
        sleep(5)
        pyautogui.press('shift')
        sleep(5)
        pyautogui.press('b')
        sleep(5)
        pyautogui.press('backspace')

def startproc(status_circle: tk.Label, green_circle) -> None:
    """Start the jiggle process."""
    global process
    if process is not None and process.is_alive():
        root.bell()
        info("MJ already running")
        return
    logging.info("Starting the jiggle process")
    process = multiprocessing.Process(target=jiggle)
    process.start()
    if process.is_alive():
        logging.info("Jiggle process started successfully")
    else:
        logging.error("Failed to start the jiggle process")
    status_circle.configure(image=green_circle)
    status_circle.image = green_circle
    root.update()

def stopproc(status_circle: tk.Label, red_circle) -> None:
    """Stop the jiggle process."""
    global process
    if process is None or not process.is_alive():
        root.bell()
        info("MJ is not running")
        return
    process.terminate()
    process = None
    status_circle.configure(image=red_circle)
    status_circle.image = red_circle
    root.update()

def safe_close() -> None:
    """Stop the jiggle process and close the window safely."""
    global process
    if process is not None and process.is_alive():
        process.terminate()
    root.destroy()

def create_circle_image(diameter, color):
    """Create a circular image with the given diameter and color."""
    image = Image.new("RGBA", (diameter, diameter), (255, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.ellipse((0, 0, diameter, diameter), fill=color)
    return ImageTk.PhotoImage(image)

def main() -> None:
    """Main function to run the application."""
    multiprocessing.freeze_support()  # for macOS and Windows compatibility
    global root
    root = tk.Tk()
    root.title("MJ")
    icon_image = Image.open(icon_path)
    icon_photo = ImageTk.PhotoImage(icon_image, master=root)
    root.iconphoto(False, icon_photo)
    root.configure(background="#dfdfdf")
    root.geometry("310x150")

    # Create circular images for status
    red_circle = create_circle_image(20, "#ff0000")
    green_circle = create_circle_image(20, "#00cc00")

    status_circle = tk.Label(root, image=red_circle, borderwidth=0)
    status_circle.image = red_circle
    status_circle.place(x=280, y=15)

    btn_giggle = tk.Button(root, text="Start", command=partial(startproc, status_circle, green_circle))
    btn_giggle.place(x=70, y=70)
    btn_stop = tk.Button(root, text="Stop", command=partial(stopproc, status_circle, red_circle))
    btn_stop.place(x=190, y=70)
    root.protocol("WM_DELETE_WINDOW", safe_close)
    root.mainloop()

if __name__ == "__main__":
    process = None
    main()
