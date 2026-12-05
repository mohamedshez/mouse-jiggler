from __future__ import annotations

import logging
import sys
from time import monotonic
import tkinter as tk
from tkinter import font as tkfont, messagebox, ttk
from typing import Dict, List, Optional

from PIL import Image, ImageDraw, ImageTk

from .activity import JigglerService
from .config import PATTERN_RANDOM, AppConfig
from .preferences import PreferenceStore, UserPreferences
from .theme import AUTO_THEME, ThemePalette, palette_for_theme, resolve_theme_mode

LOGGER = logging.getLogger(__name__)

# San Francisco only exists on macOS; Windows ships Segoe UI.
if sys.platform == "win32":
    DISPLAY_FONT = "Segoe UI"
    TEXT_FONT = "Segoe UI"
elif sys.platform == "darwin":
    DISPLAY_FONT = "SF Pro Display"
    TEXT_FONT = "SF Pro Text"
else:
    DISPLAY_FONT = "TkDefaultFont"
    TEXT_FONT = "TkDefaultFont"

if sys.platform == "win32":
    DEVICE_NAME = "PC"
elif sys.platform == "darwin":
    DEVICE_NAME = "Mac"
else:
    DEVICE_NAME = "computer"

# Window sizing: the window grows to fit its content, up to the screen height.
MIN_WINDOW_WIDTH = 540
MIN_WINDOW_HEIGHT = 360
WINDOW_CHROME_HEIGHT = 40  # title bar and window borders
DOCK_AND_MENU_RESERVE = 80  # used where the usable screen area is not known
SLIDER_THUMB_SIZE = 18
SLIDER_TROUGH_HEIGHT = 6
SCROLL_STEP_PIXELS = 24

SHOW_ADVANCED_LABEL = "\u25b8  Advanced settings"
HIDE_ADVANCED_LABEL = "\u25be  Advanced settings"

QUIT_SHORTCUT_LABEL = "Command+Q" if sys.platform == "darwin" else "Ctrl+Q"


class MouseJigglerApp:
    """Tkinter user interface for the mouse jiggler."""

    def __init__(self, config: AppConfig, service: JigglerService, preference_store: PreferenceStore) -> None:
        self._config = config
        self._service = service
        self._preference_store = preference_store
        self._preferences = self._preference_store.load()
        self._root = tk.Tk()
        self._container: Optional[ttk.Frame] = None
        self._canvas: Optional[tk.Canvas] = None
        self._canvas_window: Optional[int] = None
        self._scroll_body: Optional[ttk.Frame] = None
        self._scrollbar: Optional[ttk.Scrollbar] = None
        self._scroll_visible = False
        self._input_font: Optional[tkfont.Font] = None
        self._initial_width = MIN_WINDOW_WIDTH
        self._style: Optional[ttk.Style] = None
        self._icon_photo: Optional[ImageTk.PhotoImage] = None
        self._wrap_labels: List[tk.Widget] = []
        self._status_images: Dict[str, ImageTk.PhotoImage] = {}
        self._status_circle: Optional[ttk.Label] = None
        self._status_frame: Optional[ttk.Frame] = None
        self._actions_frame: Optional[ttk.Frame] = None
        self._settings_frame: Optional[ttk.Frame] = None
        self._advanced_settings_frame: Optional[ttk.Frame] = None
        self._start_button: Optional[ttk.Button] = None
        self._stop_button: Optional[ttk.Button] = None
        self._reset_button: Optional[ttk.Button] = None
        self._preset_combo: Optional[ttk.Combobox] = None
        self._advanced_toggle: Optional[ttk.Button] = None
        self._slider_scales: List[ttk.Scale] = []
        self._slider_entries: List[ttk.Entry] = []
        self._size_scale: Optional[ttk.Scale] = None
        self._size_entry: Optional[ttk.Entry] = None
        self._syncing_sliders = False
        self._slider_images: Dict[str, tuple] = {}
        self._keyboard_checkbox: Optional[ttk.Checkbutton] = None
        self._theme_combo: Optional[ttk.Combobox] = None
        self._timer_job: Optional[str] = None
        self._theme_poll_job: Optional[str] = None
        self._started_at: Optional[float] = None
        self._last_layout_signature: Optional[tuple[int, int]] = None
        self._status_indicator_size = self._config.status_indicator_diameter
        self._current_resolved_theme = resolve_theme_mode(self._preferences.theme_mode)

        self._status_text = tk.StringVar(value="Stopped")
        self._detail_text = tk.StringVar(value="Pick a movement, then click Start.")
        self._runtime_text = tk.StringVar(value="Not running")
        self._footer_text = tk.StringVar(
            value=f"Enter starts, Esc stops, {QUIT_SHORTCUT_LABEL} quits."
        )
        self._preset_name = tk.StringVar(value=self._preferences.preset_name or self._config.default_preset_name)
        self._preset_description = tk.StringVar(value="")
        self._pause_seconds = tk.StringVar()
        self._move_duration = tk.StringVar()
        self._margin = tk.StringVar()
        self._movement_size = tk.StringVar()
        self._use_keyboard_nudge = tk.BooleanVar(value=self._preferences.use_keyboard_nudge)
        self._theme_mode = tk.StringVar(value=self._preferences.theme_mode or self._config.default_theme_mode)
        self._view_mode = tk.StringVar(value="Advanced" if self._preferences.advanced_mode else "Simple")

        self._build_ui()
        self._load_preferences_into_form()
        self._apply_running_state(is_running=False)
        self._apply_view_mode()
        self._root.after_idle(self._set_initial_focus)
        # Once the window is on screen its position is known, so check it fits.
        self._root.after_idle(self._fit_window_to_content)

    def run(self) -> None:
        self._root.protocol("WM_DELETE_WINDOW", self.close)
        self._root.mainloop()

    def start(self) -> None:
        if self._service.is_running:
            self._root.bell()
            self._update_status(
                is_running=True,
                detail_message="Already running.",
            )
            return

        try:
            runtime_config = self._build_runtime_config()
        except ValueError as exc:
            self._root.bell()
            messagebox.showerror(title="Check your settings", message=str(exc), parent=self._root)
            return

        if not self._service.start(runtime_config):
            self._root.bell()
            self._update_status(
                is_running=False,
                detail_message="Could not start. Please try again.",
            )
            return

        self._started_at = monotonic()
        self._apply_running_state(is_running=True)
        self._update_status(
            is_running=True,
            detail_message=self._build_running_message(runtime_config),
        )
        self._schedule_runtime_refresh()

    def stop(self) -> None:
        if not self._service.is_running:
            self._root.bell()
            self._apply_running_state(is_running=False)
            self._update_status(
                is_running=False,
                detail_message="Already stopped.",
            )
            return

        self._service.stop()
        self._started_at = None
        self._cancel_runtime_refresh()
        self._apply_running_state(is_running=False)
        self._update_status(
            is_running=False,
            detail_message="Stopped. Change any settings you want, then click Start again.",
        )

    def close(self) -> None:
        self._cancel_runtime_refresh()
        self._cancel_theme_poll()
        self._save_preferences()
        self._service.stop()
        self._root.destroy()

    def _build_ui(self) -> None:
        self._root.title(self._config.app_title)
        initial_geometry = self._saved_or_default_geometry()
        self._initial_width = int(initial_geometry.split("x", maxsplit=1)[0])
        self._root.geometry(initial_geometry)
        self._root.configure(background=self._config.background_color)
        self._root.resizable(True, True)
        self._root.minsize(MIN_WINDOW_WIDTH, MIN_WINDOW_HEIGHT)
        self._root.columnconfigure(0, weight=1)
        self._root.rowconfigure(0, weight=1)

        # Entry-style widgets ignore ttk style fonts, so they share one named font.
        self._input_font = tkfont.Font(root=self._root, family=TEXT_FONT, size=11)
        self._root.option_add("*TCombobox*Listbox.font", self._input_font)

        self._configure_style()
        self._set_window_icon()
        self._bind_shortcuts()

        container = ttk.Frame(self._build_scroll_area(), padding=(18, 16, 18, 14), style="Card.TFrame")
        container.grid(row=0, column=0, sticky="nsew")
        container.columnconfigure(0, weight=1)
        container.rowconfigure(3, weight=1)
        self._container = container

        self._build_header(container)
        self._build_status_card(container)
        self._build_actions(container)
        self._build_settings_card(container)
        self._build_footer(container)
        self._root.bind("<Configure>", self._handle_resize)
        self._apply_theme(force=True)
        self._apply_responsive_layout(force=True)
        self._schedule_theme_poll()

    def _build_scroll_area(self) -> ttk.Frame:
        """Create the scrollable page and return the frame that holds the content.

        The page scrolls only when the window is too short to show everything,
        for example on a small or heavily scaled display.
        """
        canvas = tk.Canvas(
            self._root,
            highlightthickness=0,
            borderwidth=0,
            background=self._config.background_color,
            yscrollincrement=SCROLL_STEP_PIXELS,
        )
        canvas.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(self._root, orient="vertical", command=canvas.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        scrollbar.grid_remove()
        canvas.configure(yscrollcommand=scrollbar.set)

        body = ttk.Frame(canvas, style="Card.TFrame")
        body.columnconfigure(0, weight=1)
        body.rowconfigure(0, weight=1)
        self._canvas_window = canvas.create_window(0, 0, window=body, anchor="nw")

        self._canvas = canvas
        self._scrollbar = scrollbar
        self._scroll_body = body
        canvas.bind("<Configure>", self._sync_scroll_area)
        body.bind("<Configure>", self._sync_scroll_area)
        self._root.bind_all("<MouseWheel>", self._on_mouse_wheel)
        self._root.bind_all("<Button-4>", self._on_mouse_wheel)
        self._root.bind_all("<Button-5>", self._on_mouse_wheel)
        return body

    def _sync_scroll_area(self, _event: Optional[tk.Event] = None) -> None:
        """Keep the page as wide as the window and show the scrollbar only when needed."""
        if self._canvas is None or self._scroll_body is None or self._scrollbar is None or self._canvas_window is None:
            return

        canvas_width = self._canvas.winfo_width()
        canvas_height = self._canvas.winfo_height()
        if canvas_width <= 1 or canvas_height <= 1:
            return

        needed_height = self._scroll_body.winfo_reqheight()
        page_height = max(needed_height, canvas_height)
        self._canvas.itemconfigure(self._canvas_window, width=canvas_width, height=page_height)
        self._canvas.configure(scrollregion=(0, 0, canvas_width, page_height))

        needs_scroll = needed_height > canvas_height
        if needs_scroll == self._scroll_visible:
            return

        self._scroll_visible = needs_scroll
        if needs_scroll:
            self._scrollbar.grid()
        else:
            self._scrollbar.grid_remove()
            self._canvas.yview_moveto(0)

    def _on_mouse_wheel(self, event: tk.Event) -> None:
        if not self._scroll_visible or self._canvas is None:
            return

        widget = event.widget
        if not isinstance(widget, tk.Misc) or widget.winfo_toplevel() is not self._root:
            return  # for example the drop-down list of a combobox
        if isinstance(widget, ttk.Combobox):
            return  # the wheel changes the selected value

        if getattr(event, "num", None) == 4:
            steps = -3
        elif getattr(event, "num", None) == 5:
            steps = 3
        elif sys.platform == "darwin":
            steps = -event.delta
        else:
            steps = -int(event.delta / 120) * 3
        self._canvas.yview_scroll(steps, "units")

    def _usable_screen_rows(self) -> tuple[int, int]:
        """Return the top and bottom of the screen area not covered by the taskbar or Dock."""
        if sys.platform == "win32":
            try:
                import ctypes
                from ctypes import wintypes

                work_area = wintypes.RECT()
                spi_get_work_area = 0x0030
                if ctypes.windll.user32.SystemParametersInfoW(spi_get_work_area, 0, ctypes.byref(work_area), 0):
                    return work_area.top, work_area.bottom
            except (AttributeError, OSError):
                pass

        return 0, self._root.winfo_screenheight() - DOCK_AND_MENU_RESERVE

    def _fit_window_to_content(self) -> None:
        """Grow the window so nothing is cut off, and keep all of it on screen."""
        if self._scroll_body is None:
            return

        self._root.update_idletasks()
        screen_top, screen_bottom = self._usable_screen_rows()
        needed_height = self._scroll_body.winfo_reqheight()
        available_height = max(MIN_WINDOW_HEIGHT, screen_bottom - screen_top - WINDOW_CHROME_HEIGHT)
        target_height = min(needed_height, available_height)

        width = self._root.winfo_width()
        height = self._root.winfo_height()
        if width <= 1:
            width = self._initial_width
        width = max(width, MIN_WINDOW_WIDTH)
        if height < target_height:
            height = target_height
            self._root.geometry(f"{width}x{height}")

        if not self._root.winfo_viewable():
            return

        # Move the window up if growing it pushed the bottom behind the taskbar.
        window_top = self._root.winfo_y()
        lowest_top = screen_bottom - height - WINDOW_CHROME_HEIGHT
        if window_top > lowest_top:
            new_top = max(screen_top, lowest_top)
            self._root.geometry(f"{width}x{height}+{self._root.winfo_x()}+{new_top}")

    def _configure_style(self) -> None:
        style = ttk.Style(self._root)
        self._style = style
        for theme_name in ("clam", "alt", "default"):
            if theme_name in style.theme_names():
                style.theme_use(theme_name)
                break

        style.configure("Card.TFrame")
        style.configure("Surface.TFrame")
        style.configure("Title.TLabel", font=(DISPLAY_FONT, 18, "bold"))
        style.configure("Subtitle.TLabel", font=(TEXT_FONT, 10))
        style.configure("PageHint.TLabel", font=(TEXT_FONT, 10))
        style.configure("SectionText.TLabel", font=(TEXT_FONT, 11))
        style.configure("SectionHint.TLabel", font=(TEXT_FONT, 10))
        style.configure("Section.TFrame", relief="solid", borderwidth=1)
        style.configure("StatusTitle.TLabel", font=(TEXT_FONT, 12, "bold"))
        style.configure("StatusDetail.TLabel")
        style.configure("Runtime.TLabel", padding=(10, 4), font=(TEXT_FONT, 10, "bold"))
        style.configure(
            "Primary.TButton",
            font=(TEXT_FONT, 11, "bold"),
            padding=(18, 10),
        )
        style.configure(
            "Secondary.TButton",
            font=(TEXT_FONT, 11, "bold"),
            padding=(18, 10),
        )
        style.configure(
            "Danger.TButton",
            font=(TEXT_FONT, 11, "bold"),
            padding=(18, 10),
        )
        style.configure("TButton", padding=(16, 9))
        style.configure("TCombobox", padding=(8, 4))
        style.configure("Focus.TCombobox", padding=(12, 8))
        style.configure("TSpinbox", padding=(8, 4))
        style.configure("TCheckbutton")

    def _set_window_icon(self) -> None:
        if not self._config.icon_path.exists():
            LOGGER.warning("Icon file not found: %s", self._config.icon_path)
            return

        if sys.platform == "win32":
            # A native .ico gives Windows the right sizes for the title bar and taskbar.
            try:
                self._root.iconbitmap(default=str(self._config.icon_path))
                return
            except tk.TclError as exc:
                LOGGER.warning("Unable to set the Windows icon, falling back: %s", exc)

        try:
            with Image.open(self._config.icon_path) as icon_image:
                self._icon_photo = ImageTk.PhotoImage(icon_image.copy(), master=self._root)
        except OSError as exc:
            LOGGER.warning("Unable to load application icon: %s", exc)
            return

        if self._icon_photo is not None:
            self._root.iconphoto(False, self._icon_photo)

    def _bind_shortcuts(self) -> None:
        self._root.bind("<Return>", lambda _event: self.start())
        self._root.bind("<Escape>", lambda _event: self.stop())
        if sys.platform == "darwin":
            self._root.bind("<Command-q>", lambda _event: self.close())
            # Quit from the menu bar or the Dock must also stop the jiggler.
            self._root.createcommand("::tk::mac::Quit", self.close)
        self._root.bind("<Control-q>", lambda _event: self.close())

    def _build_header(self, parent: ttk.Frame) -> None:
        header = ttk.Frame(parent, style="Card.TFrame")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        header.columnconfigure(0, weight=1)

        ttk.Label(header, text=self._config.app_title, style="Title.TLabel").grid(row=0, column=0, sticky="w")
        subtitle_label = ttk.Label(
            header,
            text=f"Keeps your {DEVICE_NAME} awake by moving the mouse. Pick a movement and click Start.",
            style="Subtitle.TLabel",
            justify="left",
        )
        subtitle_label.grid(row=1, column=0, sticky="ew", pady=(4, 0))
        self._track_wrap_label(subtitle_label)

    def _build_status_card(self, parent: ttk.Frame) -> None:
        status_frame = ttk.Frame(parent, style="Section.TFrame", padding=14)
        status_frame.grid(row=1, column=0, sticky="nsew", pady=(0, 12))
        status_frame.columnconfigure(0, weight=0)
        status_frame.columnconfigure(1, weight=1)
        self._status_frame = status_frame

        self._refresh_status_images(self._status_indicator_size)

        self._status_circle = ttk.Label(status_frame, style="StatusDetail.TLabel")
        stopped_image = self._status_images["stopped"]
        self._status_circle.configure(image=stopped_image)
        self._status_circle.image = stopped_image
        self._status_circle.grid(row=0, column=0, rowspan=3, sticky="n", padx=(0, 16), pady=(4, 0))

        ttk.Label(status_frame, textvariable=self._status_text, style="StatusTitle.TLabel").grid(
            row=0, column=1, sticky="w"
        )
        detail_label = ttk.Label(
            status_frame,
            textvariable=self._detail_text,
            style="StatusDetail.TLabel",
            justify="left",
        )
        detail_label.grid(row=1, column=1, sticky="ew", pady=(4, 0))
        self._track_wrap_label(detail_label)
        ttk.Label(status_frame, textvariable=self._runtime_text, style="Runtime.TLabel").grid(
            row=2, column=1, sticky="w", pady=(8, 0)
        )

    def _build_settings_card(self, parent: ttk.Frame) -> None:
        settings_frame = ttk.Frame(parent, style="Section.TFrame", padding=14)
        settings_frame.grid(row=3, column=0, sticky="nsew", pady=(0, 12))
        settings_frame.columnconfigure(0, weight=1)
        self._settings_frame = settings_frame

        ttk.Label(settings_frame, text="Movement", style="StatusTitle.TLabel").grid(row=0, column=0, sticky="w", pady=(0, 6))

        preset_names = [preset.name for preset in self._config.activity_presets]
        self._preset_combo = ttk.Combobox(
            settings_frame,
            textvariable=self._preset_name,
            values=preset_names,
            state="readonly",
            style="Focus.TCombobox",
            font=self._input_font,
        )
        self._preset_combo.grid(row=1, column=0, sticky="ew", pady=(2, 8))
        self._preset_combo.bind("<<ComboboxSelected>>", self._on_preset_selected)

        preset_description_label = ttk.Label(
            settings_frame,
            textvariable=self._preset_description,
            style="SectionHint.TLabel",
            justify="left",
        )
        preset_description_label.grid(row=2, column=0, sticky="ew", pady=(0, 6))
        self._track_wrap_label(preset_description_label)

        self._advanced_toggle = ttk.Button(
            settings_frame,
            text=SHOW_ADVANCED_LABEL,
            command=self._toggle_advanced,
            style="Link.TButton",
            takefocus=False,
        )
        self._advanced_toggle.grid(row=3, column=0, sticky="w", pady=(4, 0))

        advanced_frame = ttk.Frame(settings_frame, style="Surface.TFrame")
        advanced_frame.grid(row=4, column=0, sticky="ew", pady=(8, 0))
        advanced_frame.columnconfigure(1, weight=1)
        self._advanced_settings_frame = advanced_frame

        self._add_slider_row(
            advanced_frame, 0, "Repeat every", self._pause_seconds,
            minimum=self._config.min_pause_seconds, maximum=120, step=1, decimals=0, unit="sec",
        )
        self._size_scale, self._size_entry = self._add_slider_row(
            advanced_frame, 1, "Movement size", self._movement_size,
            minimum=self._config.min_movement_size, maximum=600, step=5, decimals=0, unit="px",
        )
        self._add_slider_row(
            advanced_frame, 2, "Time per stroke", self._move_duration,
            minimum=0.05, maximum=2.0, step=0.05, decimals=2, unit="sec",
        )
        self._add_slider_row(
            advanced_frame, 3, "Keep from edges", self._margin,
            minimum=self._config.min_margin, maximum=300, step=5, decimals=0, unit="px",
        )

        self._keyboard_checkbox = ttk.Checkbutton(
            advanced_frame,
            text="Also press keys",
            variable=self._use_keyboard_nudge,
        )
        self._keyboard_checkbox.grid(row=4, column=0, columnspan=4, sticky="w", pady=(6, 0))

        keyboard_hint_label = ttk.Label(
            advanced_frame,
            text="Helps with stricter idle checks, but it may type into the app you are using.",
            style="SectionHint.TLabel",
            justify="left",
        )
        keyboard_hint_label.grid(row=5, column=0, columnspan=4, sticky="ew", pady=(0, 4))
        self._track_wrap_label(keyboard_hint_label)

        ttk.Label(advanced_frame, text="Theme", style="SectionText.TLabel").grid(row=6, column=0, sticky="w", pady=6)
        self._theme_combo = ttk.Combobox(
            advanced_frame,
            textvariable=self._theme_mode,
            values=list(self._config.theme_mode_options),
            state="readonly",
            font=self._input_font,
        )
        self._theme_combo.grid(row=6, column=1, sticky="ew", padx=12, pady=6)
        self._theme_combo.bind("<<ComboboxSelected>>", self._on_theme_selected)

        self._reset_button = ttk.Button(advanced_frame, text="Reset", command=self._reset_settings, style="Small.TButton")
        self._reset_button.grid(row=6, column=2, columnspan=2, sticky="e", pady=6)

    def _add_slider_row(
        self,
        parent: ttk.Frame,
        row: int,
        label: str,
        variable: tk.StringVar,
        *,
        minimum: float,
        maximum: float,
        step: float,
        decimals: int,
        unit: str,
    ) -> tuple[ttk.Scale, ttk.Entry]:
        """Add one setting: a slider for quick changes and a box for exact values.

        ``variable`` holds the value as text and stays the single source of
        truth, so presets, saved preferences and typing all move the slider.
        """
        ttk.Label(parent, text=label, style="SectionText.TLabel").grid(row=row, column=0, sticky="w", pady=3)
        scale = ttk.Scale(parent, from_=minimum, to=maximum, orient="horizontal")
        scale.grid(row=row, column=1, sticky="ew", padx=12, pady=3)
        entry = ttk.Entry(parent, textvariable=variable, width=6, justify="right", font=self._input_font)
        entry.grid(row=row, column=2, sticky="e", pady=3)
        ttk.Label(parent, text=unit, style="SectionHint.TLabel").grid(row=row, column=3, sticky="w", padx=(6, 0), pady=3)

        def on_slide(raw_value: str) -> None:
            if self._syncing_sliders:
                return
            stepped = round(float(raw_value) / step) * step
            stepped = min(max(stepped, minimum), maximum)
            self._syncing_sliders = True
            try:
                variable.set(f"{stepped:.{decimals}f}")
            finally:
                self._syncing_sliders = False

        def on_text(*_args: object) -> None:
            if self._syncing_sliders:
                return
            try:
                value = float(variable.get())
            except ValueError:
                return
            self._syncing_sliders = True
            try:
                scale.set(min(max(value, minimum), maximum))
            finally:
                self._syncing_sliders = False

        scale.configure(command=on_slide)
        variable.trace_add("write", on_text)
        on_text()

        self._slider_scales.append(scale)
        self._slider_entries.append(entry)
        return scale, entry

    def _toggle_advanced(self) -> None:
        self._view_mode.set("Simple" if self._view_mode.get() == "Advanced" else "Advanced")
        self._apply_view_mode()

    def _build_actions(self, parent: ttk.Frame) -> None:
        actions = ttk.Frame(parent, style="Card.TFrame")
        actions.grid(row=2, column=0, sticky="ew", pady=(0, 12))
        actions.columnconfigure((0, 1), weight=1, uniform="actions")
        self._actions_frame = actions

        self._start_button = ttk.Button(actions, text="Start", command=self.start, style="Primary.TButton")
        self._start_button.grid(row=0, column=0, sticky="ew", padx=(0, 6))

        self._stop_button = ttk.Button(actions, text="Stop", command=self.stop, style="Danger.TButton")
        self._stop_button.grid(row=0, column=1, sticky="ew", padx=(6, 0))

    def _build_footer(self, parent: ttk.Frame) -> None:
        footer_label = ttk.Label(
            parent,
            textvariable=self._footer_text,
            style="PageHint.TLabel",
            justify="left",
        )
        footer_label.grid(row=4, column=0, sticky="ew")
        self._track_wrap_label(footer_label)

    def _on_preset_selected(self, _event: Optional[tk.Event] = None) -> None:
        self._load_preset(self._preset_name.get())

    def _on_theme_selected(self, _event: Optional[tk.Event] = None) -> None:
        self._apply_theme(force=True)
        self._schedule_theme_poll()

    def _load_preset(self, preset_name: str) -> None:
        preset = self._config.get_preset(preset_name)
        self._preset_name.set(preset.name)
        self._preset_description.set(preset.description)
        self._pause_seconds.set(f"{preset.pause_seconds:.0f}" if preset.pause_seconds.is_integer() else f"{preset.pause_seconds:.2f}")
        self._move_duration.set(f"{preset.move_duration:.2f}")
        self._margin.set(str(preset.margin))
        self._movement_size.set(str(preset.movement_size))
        self._apply_running_state(is_running=self._service.is_running)

    def _selected_pattern(self) -> str:
        return self._config.get_preset(self._preset_name.get()).pattern

    def _load_preferences_into_form(self) -> None:
        preset_name = self._preferences.preset_name or self._config.default_preset_name
        self._load_preset(preset_name)

        if self._preferences.pause_seconds is not None:
            self._pause_seconds.set(f"{self._preferences.pause_seconds:g}")
        if self._preferences.move_duration is not None:
            self._move_duration.set(f"{self._preferences.move_duration:g}")
        if self._preferences.margin is not None:
            self._margin.set(str(self._preferences.margin))
        if self._preferences.movement_size is not None:
            self._movement_size.set(str(self._preferences.movement_size))

        self._use_keyboard_nudge.set(self._preferences.use_keyboard_nudge)
        self._theme_mode.set(self._preferences.theme_mode or self._config.default_theme_mode)
        self._view_mode.set("Advanced" if self._preferences.advanced_mode else "Simple")

    def _save_preferences(self) -> None:
        preferences = UserPreferences(
            window_width=max(self._root.winfo_width(), self._root.winfo_reqwidth()),
            window_height=max(self._root.winfo_height(), self._root.winfo_reqheight()),
            preset_name=self._preset_name.get() or self._config.default_preset_name,
            pause_seconds=self._parse_optional_float(self._pause_seconds.get()),
            move_duration=self._parse_optional_float(self._move_duration.get()),
            margin=self._parse_optional_int(self._margin.get()),
            movement_size=self._parse_optional_int(self._movement_size.get()),
            use_keyboard_nudge=self._use_keyboard_nudge.get(),
            theme_mode=self._theme_mode.get() or self._config.default_theme_mode,
            advanced_mode=self._view_mode.get() == "Advanced",
        )
        self._preference_store.save(preferences)

    def _saved_or_default_geometry(self) -> str:
        default_width, _default_height = (int(part) for part in self._config.window_size.split("x", maxsplit=1))
        width = max(MIN_WINDOW_WIDTH, self._preferences.window_width or default_width)
        # The window grows to fit its content, so start from the smallest size.
        height = max(MIN_WINDOW_HEIGHT, self._preferences.window_height or MIN_WINDOW_HEIGHT)
        return f"{width}x{height}"

    def _reset_settings(self) -> None:
        self._use_keyboard_nudge.set(self._config.use_keyboard_nudge)
        self._theme_mode.set(self._config.default_theme_mode)
        self._load_preset(self._config.default_preset_name)
        self._apply_theme(force=True)
        self._schedule_theme_poll()
        self._update_status(
            is_running=self._service.is_running,
            detail_message="Settings were reset to the default mode.",
        )

    def _apply_view_mode(self) -> None:
        if self._advanced_settings_frame is None:
            return

        is_advanced = self._view_mode.get() == "Advanced"
        if is_advanced:
            self._advanced_settings_frame.grid()
        else:
            self._advanced_settings_frame.grid_remove()
        if self._advanced_toggle is not None:
            self._advanced_toggle.configure(text=HIDE_ADVANCED_LABEL if is_advanced else SHOW_ADVANCED_LABEL)

        self._apply_responsive_layout(force=True)
        self._fit_window_to_content()

    def _set_initial_focus(self) -> None:
        """Focus Start so pressing Enter or Space begins straight away."""
        if self._start_button is not None:
            self._start_button.focus_set()

    def _build_runtime_config(self) -> AppConfig:
        pause_seconds = self._parse_float(
            self._pause_seconds.get(),
            label="Repeat every",
            minimum=self._config.min_pause_seconds,
        )
        move_duration = self._parse_float(
            self._move_duration.get(),
            label="Time per stroke",
            minimum=self._config.min_move_duration,
        )
        margin = self._parse_int(
            self._margin.get(),
            label="Keep from edges",
            minimum=self._config.min_margin,
        )
        movement_size = self._parse_int(
            self._movement_size.get(),
            label="Movement size",
            minimum=self._config.min_movement_size,
        )

        runtime_config = self._config.with_runtime_settings(
            pause_seconds=pause_seconds,
            move_duration=move_duration,
            margin=margin,
            use_keyboard_nudge=self._use_keyboard_nudge.get(),
            pattern=self._selected_pattern(),
            movement_size=movement_size,
        )
        self._movement_size.set(str(runtime_config.movement_size))
        self._pause_seconds.set(f"{runtime_config.pause_seconds:g}")
        self._move_duration.set(f"{runtime_config.move_duration:g}")
        self._margin.set(str(runtime_config.margin))
        return runtime_config

    def _apply_running_state(self, is_running: bool) -> None:
        self._set_button_state(self._start_button, disabled=is_running)
        self._set_button_state(self._stop_button, disabled=not is_running)
        self._set_button_state(self._reset_button, disabled=is_running)

        self._set_input_state(self._preset_combo, disabled=is_running, readonly=True)
        self._set_input_state(self._theme_combo, disabled=is_running, readonly=True)
        self._set_input_state(self._keyboard_checkbox, disabled=is_running)

        # A random glide has no shape, so its size setting does not apply.
        size_unused = self._selected_pattern() == PATTERN_RANDOM
        for scale in self._slider_scales:
            disabled = is_running or (scale is self._size_scale and size_unused)
            scale.state(["disabled"] if disabled else ["!disabled"])
        for entry in self._slider_entries:
            disabled = is_running or (entry is self._size_entry and size_unused)
            self._set_input_state(entry, disabled=disabled)

    def _update_status(self, is_running: bool, detail_message: str) -> None:
        if self._status_circle is None:
            return

        state = "running" if is_running else "stopped"
        image = self._status_images[state]
        self._status_circle.configure(image=image)
        self._status_circle.image = image
        self._status_text.set("Running" if is_running else "Stopped")
        self._detail_text.set(detail_message)

        if not is_running and self._started_at is None:
            self._runtime_text.set("Not running")

    def _build_running_message(self, runtime_config: AppConfig) -> str:
        keyboard_note = "with key presses" if runtime_config.use_keyboard_nudge else "mouse only"
        return (
            f"{self._preset_name.get()} movement every {runtime_config.pause_seconds:g} seconds, "
            f"{keyboard_note}."
        )

    def _schedule_runtime_refresh(self) -> None:
        self._cancel_runtime_refresh()
        self._refresh_runtime_text()

    def _refresh_runtime_text(self) -> None:
        if not self._service.is_running:
            self._started_at = None
            self._apply_running_state(is_running=False)
            self._update_status(
                is_running=False,
                detail_message="Stopped. Change any settings you want, then click Start again.",
            )
            self._timer_job = None
            return

        elapsed_seconds = 0 if self._started_at is None else int(monotonic() - self._started_at)
        self._runtime_text.set(f"Running for {self._format_duration(elapsed_seconds)}")
        self._timer_job = self._root.after(1000, self._refresh_runtime_text)

    def _cancel_runtime_refresh(self) -> None:
        if self._timer_job is not None:
            self._root.after_cancel(self._timer_job)
            self._timer_job = None

    def _apply_theme(self, force: bool = False) -> None:
        requested_mode = self._theme_mode.get() or self._config.default_theme_mode
        resolved_theme = resolve_theme_mode(requested_mode)
        if not force and resolved_theme == self._current_resolved_theme:
            return

        self._current_resolved_theme = resolved_theme
        palette = palette_for_theme(resolved_theme, self._config.accent_color, self._config.secondary_text_color)
        self._root.configure(background=palette.page_background)
        if self._canvas is not None:
            self._canvas.configure(background=palette.page_background)

        if self._style is None:
            return

        self._style.configure("Card.TFrame", background=palette.page_background)
        self._style.configure("Surface.TFrame", background=palette.surface_background)
        self._style.configure("Title.TLabel", background=palette.page_background, foreground=palette.text_color)
        self._style.configure("Subtitle.TLabel", background=palette.page_background, foreground=palette.secondary_text_color)
        self._style.configure("PageHint.TLabel", background=palette.page_background, foreground=palette.secondary_text_color)
        self._style.configure("SectionText.TLabel", background=palette.surface_background, foreground=palette.text_color)
        self._style.configure("SectionHint.TLabel", background=palette.surface_background, foreground=palette.secondary_text_color)
        self._style.configure(
            "Section.TFrame",
            background=palette.surface_background,
            bordercolor=palette.surface_border,
            lightcolor=palette.surface_border,
            darkcolor=palette.surface_border,
            relief="solid",
            borderwidth=1,
        )
        self._style.configure("StatusTitle.TLabel", background=palette.surface_background, foreground=palette.text_color)
        self._style.configure("StatusDetail.TLabel", background=palette.surface_background, foreground=palette.secondary_text_color)
        self._style.configure(
            "Runtime.TLabel",
            background=palette.runtime_background,
            foreground=palette.runtime_text_color,
        )
        self._style.configure("TLabel", background=palette.surface_background, foreground=palette.text_color)
        self._style.configure("TCheckbutton", background=palette.surface_background, foreground=palette.text_color)
        self._style.map("TCheckbutton", foreground=[("disabled", palette.secondary_text_color), ("!disabled", palette.text_color)])
        self._style.configure("TRadiobutton", background=palette.surface_background, foreground=palette.text_color)
        self._style.map(
            "TRadiobutton",
            background=[("active", palette.surface_background)],
            foreground=[("disabled", palette.secondary_text_color), ("!disabled", palette.text_color)],
        )
        self._style.configure(
            "Vertical.TScrollbar",
            background=palette.button_secondary_background,
            troughcolor=palette.page_background,
            bordercolor=palette.page_background,
            arrowcolor=palette.text_color,
        )
        self._style.configure(
            "TCombobox",
            fieldbackground=palette.input_background,
            foreground=palette.input_text_color,
            bordercolor=palette.input_border,
            insertcolor=palette.input_text_color,
        )
        self._style.configure(
            "Focus.TCombobox",
            fieldbackground=palette.input_background,
            foreground=palette.input_text_color,
            bordercolor=palette.accent_color,
            insertcolor=palette.input_text_color,
        )
        self._style.map(
            "TCombobox",
            fieldbackground=[("readonly", palette.input_background), ("disabled", palette.surface_background)],
            foreground=[("readonly", palette.input_text_color), ("disabled", palette.secondary_text_color)],
        )
        self._style.map(
            "Focus.TCombobox",
            fieldbackground=[("readonly", palette.input_background), ("disabled", palette.surface_background)],
            foreground=[("readonly", palette.input_text_color), ("disabled", palette.secondary_text_color)],
        )
        self._style.configure(
            "TSpinbox",
            fieldbackground=palette.input_background,
            foreground=palette.input_text_color,
            bordercolor=palette.input_border,
            insertcolor=palette.input_text_color,
        )
        self._style.configure(
            "TEntry",
            fieldbackground=palette.input_background,
            foreground=palette.input_text_color,
            bordercolor=palette.input_border,
            insertcolor=palette.input_text_color,
        )
        self._style.map(
            "TEntry",
            fieldbackground=[("disabled", palette.surface_background)],
            foreground=[("disabled", palette.secondary_text_color)],
        )
        slider_style = self._ensure_slider_style(resolved_theme, palette)
        for scale in self._slider_scales:
            scale.configure(style=slider_style)
        self._style.configure(
            "Link.TButton",
            background=palette.surface_background,
            foreground=palette.accent_color,
            bordercolor=palette.surface_background,
            lightcolor=palette.surface_background,
            darkcolor=palette.surface_background,
            relief="flat",
            borderwidth=0,
            anchor="w",
        )
        self._style.map(
            "Link.TButton",
            background=[("active", palette.surface_background), ("pressed", palette.surface_background)],
            foreground=[("active", palette.text_color)],
        )
        self._style.configure(
            "TButton",
            background=palette.button_secondary_background,
            foreground=palette.button_secondary_text,
            bordercolor=palette.surface_border,
            lightcolor=palette.button_secondary_background,
            darkcolor=palette.button_secondary_background,
        )
        self._style.map(
            "Primary.TButton",
            background=[("!disabled", palette.accent_color), ("disabled", palette.surface_border)],
            foreground=[("!disabled", palette.accent_text_color), ("disabled", palette.secondary_text_color)],
        )
        self._style.map(
            "Secondary.TButton",
            background=[("!disabled", palette.button_secondary_background), ("disabled", palette.surface_border)],
            foreground=[("!disabled", palette.button_secondary_text), ("disabled", palette.secondary_text_color)],
        )
        danger_background = "#dc2626" if resolved_theme == "Light" else "#ef4444"
        danger_foreground = "#ffffff" if resolved_theme == "Light" else "#111827"
        self._style.map(
            "Danger.TButton",
            background=[("!disabled", danger_background), ("disabled", palette.surface_border)],
            foreground=[("!disabled", danger_foreground), ("disabled", palette.secondary_text_color)],
        )
        self._style.map(
            "TButton",
            background=[("disabled", palette.surface_border), ("active", palette.surface_border)],
            foreground=[("disabled", palette.secondary_text_color)],
        )

    def _ensure_slider_style(self, theme_name: str, palette: ThemePalette) -> str:
        """Return a slider style for the theme: a thin track with a round handle."""
        style_name = f"{theme_name}.Jiggler.Horizontal.TScale"
        if self._style is None:
            return "Horizontal.TScale"

        if theme_name not in self._slider_images:
            handle = self._create_handle_image(palette.accent_color, palette.surface_background)
            handle_disabled = self._create_handle_image(palette.input_border, palette.surface_background)
            track = self._create_track_image(palette.surface_border)
            self._slider_images[theme_name] = (handle, handle_disabled, track)

            prefix = f"{theme_name}.Jiggler.Scale"
            self._style.element_create(f"{prefix}.slider", "image", handle, ("disabled", handle_disabled))
            self._style.element_create(f"{prefix}.trough", "image", track, border=(4, 0), sticky="ew")
            self._style.layout(
                style_name,
                [(f"{prefix}.trough", {"sticky": "nswe", "children": [(f"{prefix}.slider", {"side": "left", "sticky": ""})]})],
            )

        self._style.configure(style_name, background=palette.surface_background)
        self._style.map(
            style_name,
            background=[("disabled", palette.surface_background), ("active", palette.surface_background)],
        )
        return style_name

    def _schedule_theme_poll(self) -> None:
        self._cancel_theme_poll()
        if (self._theme_mode.get() or self._config.default_theme_mode) == AUTO_THEME:
            self._theme_poll_job = self._root.after(2000, self._poll_system_theme)

    def _poll_system_theme(self) -> None:
        self._theme_poll_job = None
        self._apply_theme(force=False)
        self._schedule_theme_poll()

    def _cancel_theme_poll(self) -> None:
        if self._theme_poll_job is not None:
            self._root.after_cancel(self._theme_poll_job)
            self._theme_poll_job = None

    def _handle_resize(self, _event: tk.Event) -> None:
        self._apply_responsive_layout()

    def _track_wrap_label(self, label: tk.Widget) -> None:
        self._wrap_labels.append(label)
        self._update_wrap_lengths()

    def _update_wrap_lengths(self) -> None:
        if self._container is None:
            return

        container_width = max(self._container.winfo_width(), 540)
        wraplength = max(260, container_width - 70)
        for label in self._wrap_labels:
            label.configure(wraplength=wraplength)

    def _apply_responsive_layout(self, force: bool = False) -> None:
        if self._container is None:
            return

        window_width = max(self._root.winfo_width(), 540)
        window_height = max(self._root.winfo_height(), 560)
        signature = (window_width, window_height)
        if not force and signature == self._last_layout_signature:
            return

        self._last_layout_signature = signature
        if window_width >= 1100:
            size_mode = 2
        elif window_width >= 760:
            size_mode = 1
        else:
            size_mode = 0

        max_content_width = 900
        side_padding = max(18, (window_width - max_content_width) // 2)
        top_padding = 16 + (size_mode * 6)
        bottom_padding = 14 + (size_mode * 6)
        self._container.grid_configure(padx=side_padding, pady=(top_padding, bottom_padding))

        self._apply_scaled_styles(size_mode)
        self._apply_scaled_section_spacing(size_mode)
        self._refresh_status_images(self._scaled_status_indicator_size(size_mode))
        self._update_wrap_lengths()

    def _apply_scaled_styles(self, size_mode: int) -> None:
        if self._style is None:
            return

        title_size = 18 + (size_mode * 2)
        subtitle_size = 10 + size_mode
        section_size = 10 + size_mode
        status_size = 12 + (size_mode * 2)
        hint_size = 10 + size_mode
        button_padding = (18 + (size_mode * 4), 10 + (size_mode * 2))
        input_padding = (8 + (size_mode * 2), 4 + size_mode)

        self._style.configure("Title.TLabel", font=(DISPLAY_FONT, title_size, "bold"))
        self._style.configure("Subtitle.TLabel", font=(TEXT_FONT, subtitle_size))
        self._style.configure("PageHint.TLabel", font=(TEXT_FONT, hint_size))
        self._style.configure("SectionText.TLabel", font=(TEXT_FONT, 11 + size_mode))
        self._style.configure("SectionHint.TLabel", font=(TEXT_FONT, hint_size))
        self._style.configure("StatusTitle.TLabel", font=(TEXT_FONT, status_size, "bold"))
        self._style.configure("StatusDetail.TLabel", font=(TEXT_FONT, subtitle_size + 1))
        self._style.configure("Runtime.TLabel", font=(TEXT_FONT, hint_size, "bold"), padding=(12 + (size_mode * 2), 5 + size_mode))
        self._style.configure("TButton", font=(TEXT_FONT, 11 + size_mode), padding=button_padding)
        self._style.configure("Primary.TButton", font=(TEXT_FONT, 11 + size_mode, "bold"), padding=button_padding)
        self._style.configure("Secondary.TButton", font=(TEXT_FONT, 11 + size_mode, "bold"), padding=button_padding)
        self._style.configure("Danger.TButton", font=(TEXT_FONT, 11 + size_mode, "bold"), padding=button_padding)
        self._style.configure("TCombobox", font=(TEXT_FONT, 11 + size_mode), padding=input_padding)
        self._style.configure("Focus.TCombobox", font=(TEXT_FONT, 12 + size_mode, "bold"), padding=(12 + (size_mode * 3), 8 + (size_mode * 2)))
        self._style.configure("TEntry", padding=input_padding)
        self._style.configure("Link.TButton", font=(TEXT_FONT, 11 + size_mode), padding=(0, 4))
        self._style.configure("Small.TButton", font=(TEXT_FONT, 10 + size_mode), padding=(10 + (size_mode * 2), 4 + size_mode))
        self._style.configure("TCheckbutton", font=(TEXT_FONT, 11 + size_mode))
        self._style.configure("TRadiobutton", font=(TEXT_FONT, 11 + size_mode))
        if self._input_font is not None:
            self._input_font.configure(size=11 + size_mode)

    def _apply_scaled_section_spacing(self, size_mode: int) -> None:
        base_pad = 12 + (size_mode * 4)
        button_gap = 6 + (size_mode * 2)

        for frame in (self._status_frame, self._actions_frame, self._settings_frame):
            if frame is not None:
                frame.grid_configure(pady=(0, base_pad))
        for card in (self._status_frame, self._settings_frame):
            if card is not None:
                card.configure(padding=14 + (size_mode * 4))
        if self._start_button is not None:
            self._start_button.grid_configure(padx=(0, button_gap), ipady=size_mode + 1)
        if self._stop_button is not None:
            self._stop_button.grid_configure(padx=(button_gap, 0), ipady=size_mode + 1)
        if self._preset_combo is not None:
            self._preset_combo.grid_configure(ipady=size_mode + 2)
        if self._container is not None:
            self._container.configure(padding=(18 + (size_mode * 8), 16 + (size_mode * 6), 18 + (size_mode * 8), 14 + (size_mode * 6)))

    def _scaled_status_indicator_size(self, size_mode: int) -> int:
        return self._config.status_indicator_diameter + (size_mode * 6)

    def _refresh_status_images(self, diameter: int) -> None:
        if diameter == self._status_indicator_size and self._status_images:
            return

        self._status_indicator_size = diameter
        self._status_images = {
            "stopped": self._create_circle_image(diameter, self._config.status_off_color),
            "running": self._create_circle_image(diameter, self._config.status_on_color),
        }

        if self._status_circle is not None:
            state = "running" if self._service.is_running else "stopped"
            image = self._status_images[state]
            self._status_circle.configure(image=image)
            self._status_circle.image = image

    @staticmethod
    def _set_button_state(button: Optional[ttk.Button], *, disabled: bool) -> None:
        if button is None:
            return
        button.state(["disabled"] if disabled else ["!disabled"])

    @staticmethod
    def _set_input_state(widget: Optional[tk.Widget], *, disabled: bool, readonly: bool = False) -> None:
        if widget is None:
            return

        state = "disabled" if disabled else ("readonly" if readonly else "normal")
        widget.configure(state=state)

    @staticmethod
    def _parse_optional_float(raw_value: str) -> Optional[float]:
        try:
            return float(raw_value) if raw_value else None
        except ValueError:
            return None

    @staticmethod
    def _parse_optional_int(raw_value: str) -> Optional[int]:
        try:
            return int(raw_value) if raw_value else None
        except ValueError:
            return None

    @staticmethod
    def _parse_float(raw_value: str, *, label: str, minimum: float) -> float:
        try:
            value = float(raw_value)
        except ValueError as exc:
            raise ValueError(f"{label} must be a number.") from exc

        if value < minimum:
            raise ValueError(f"{label} must be at least {minimum:g}.")

        return value

    @staticmethod
    def _parse_int(raw_value: str, *, label: str, minimum: int) -> int:
        try:
            value = int(raw_value)
        except ValueError as exc:
            raise ValueError(f"{label} must be a whole number.") from exc

        if value < minimum:
            raise ValueError(f"{label} must be at least {minimum}.")

        return value

    @staticmethod
    def _format_duration(total_seconds: int) -> str:
        hours, remainder = divmod(total_seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        if hours:
            return f"{hours:d}:{minutes:02d}:{seconds:02d}"
        return f"{minutes:02d}:{seconds:02d}"

    @staticmethod
    def _create_handle_image(fill_color: str, ring_color: str) -> ImageTk.PhotoImage:
        """Draw the round slider handle, oversampled so the edge is smooth."""
        oversample = 4
        size = SLIDER_THUMB_SIZE * oversample
        image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        draw.ellipse((0, 0, size - 1, size - 1), fill=ring_color)
        inset = 2 * oversample
        draw.ellipse((inset, inset, size - 1 - inset, size - 1 - inset), fill=fill_color)
        return ImageTk.PhotoImage(image.resize((SLIDER_THUMB_SIZE, SLIDER_THUMB_SIZE), Image.LANCZOS))

    @staticmethod
    def _create_track_image(color: str) -> ImageTk.PhotoImage:
        """Draw the thin rounded slider track; ttk stretches its middle."""
        oversample = 4
        width, height = 16, SLIDER_TROUGH_HEIGHT
        image = Image.new("RGBA", (width * oversample, height * oversample), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        draw.rounded_rectangle(
            (0, 0, width * oversample - 1, height * oversample - 1),
            radius=(height * oversample) // 2,
            fill=color,
        )
        return ImageTk.PhotoImage(image.resize((width, height), Image.LANCZOS))

    @staticmethod
    def _create_circle_image(diameter: int, color: str) -> ImageTk.PhotoImage:
        oversample = 4
        size = diameter * oversample
        image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        draw.ellipse((0, 0, size - 1, size - 1), fill=color)
        return ImageTk.PhotoImage(image.resize((diameter, diameter), Image.LANCZOS))

