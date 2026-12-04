"""Save screenshots of the app window: python scripts/screenshot.py <output folder>.

Used by the Windows build to record how the window really looks.
"""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PIL import ImageGrab

from mouse_jiggler.activity import JigglerService
from mouse_jiggler.config import AppConfig
from mouse_jiggler.preferences import PreferenceStore
from mouse_jiggler.ui import MouseJigglerApp


def main() -> None:
    output_dir = Path(sys.argv[1] if len(sys.argv) > 1 else "screenshots")
    output_dir.mkdir(parents=True, exist_ok=True)

    with TemporaryDirectory() as temp_dir:
        config = AppConfig()
        app = MouseJigglerApp(config, JigglerService(config), PreferenceStore(Path(temp_dir) / "settings.json"))
        root = app._root
        root.geometry("+20+20")
        root.attributes("-topmost", True)

        def settle() -> None:
            for _ in range(5):
                root.update()

        def capture(name: str) -> None:
            settle()
            left, top = root.winfo_rootx(), root.winfo_rooty()
            box = (left, top, left + root.winfo_width(), top + root.winfo_height())
            ImageGrab.grab(bbox=box).save(output_dir / f"{name}.png")
            print(
                f"{name}: window {root.winfo_width()}x{root.winfo_height()}, "
                f"screen {root.winfo_screenwidth()}x{root.winfo_screenheight()}, "
                f"content needs {app._scroll_body.winfo_reqheight()}, scrollbar {app._scroll_visible}, "
                f"client area at {left},{top}, usable screen rows {app._usable_screen_rows()}"
            )

        capture("simple")
        app._view_mode.set("Advanced")
        app._apply_view_mode()
        capture("advanced-top")
        app._canvas.yview_moveto(1.0)
        capture("advanced-bottom")
        app._theme_mode.set("Dark")
        app._apply_theme(force=True)
        capture("advanced-dark")
        ImageGrab.grab().save(output_dir / "whole-screen.png")
        root.destroy()


if __name__ == "__main__":
    main()
