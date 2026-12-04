from __future__ import annotations

import logging
import sys
from time import monotonic
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Dict, List, Optional

from PIL import Image, ImageDraw, ImageTk

from .activity import JigglerService
from .config import AppConfig
from .preferences import PreferenceStore, UserPreferences
from .theme import AUTO_THEME, palette_for_theme, resolve_theme_mode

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
    KEEP_AWAKE_HINT = "On Windows, Start also tells your PC to stay awake while this app is running."
else:
    KEEP_AWAKE_HINT = "On macOS, Start also tells your Mac to stay awake while this app is running."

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
        self._style: Optional[ttk.Style] = None
        self._icon_photo: Optional[ImageTk.PhotoImage] = None
        self._wrap_labels: List[tk.Widget] = []
        self._status_images: Dict[str, ImageTk.PhotoImage] = {}
        self._status_circle: Optional[ttk.Label] = None
        self._status_frame: Optional[ttk.LabelFrame] = None
        self._actions_frame: Optional[ttk.LabelFrame] = None
        self._settings_frame: Optional[ttk.LabelFrame] = None
        self._advanced_settings_frame: Optional[ttk.Frame] = None
        self._start_button: Optional[ttk.Button] = None
        self._stop_button: Optional[ttk.Button] = None
        self._reset_button: Optional[ttk.Button] = None
        self._preset_combo: Optional[ttk.Combobox] = None
        self._pause_spinbox: Optional[ttk.Spinbox] = None
        self._move_spinbox: Optional[ttk.Spinbox] = None
        self._margin_spinbox: Optional[ttk.Spinbox] = None
        self._keyboard_checkbox: Optional[ttk.Checkbutton] = None
        self._theme_combo: Optional[ttk.Combobox] = None
        self._timer_job: Optional[str] = None
        self._theme_poll_job: Optional[str] = None
        self._started_at: Optional[float] = None
        self._last_layout_signature: Optional[tuple[int, int]] = None
        self._status_indicator_size = self._config.status_indicator_diameter
        self._current_resolved_theme = resolve_theme_mode(self._preferences.theme_mode)

        self._status_text = tk.StringVar(value="Stopped")
        self._detail_text = tk.StringVar(value="Pick a mode, then click Start.")
        self._runtime_text = tk.StringVar(value="Not running")
        self._footer_text = tk.StringVar(
            value=f"Tip: press Enter to start, Esc to stop, and {QUIT_SHORTCUT_LABEL} to quit."
        )
        self._preset_name = tk.StringVar(value=self._preferences.preset_name or self._config.default_preset_name)
        self._preset_description = tk.StringVar(value="")
        self._pause_seconds = tk.StringVar()
        self._move_duration = tk.StringVar()
        self._margin = tk.StringVar()
        self._use_keyboard_nudge = tk.BooleanVar(value=self._preferences.use_keyboard_nudge)
        self._theme_mode = tk.StringVar(value=self._preferences.theme_mode or self._config.default_theme_mode)
        self._view_mode = tk.StringVar(value="Advanced" if self._preferences.advanced_mode else "Simple")

        self._build_ui()
        self._load_preferences_into_form()
        self._apply_running_state(is_running=False)
        self._apply_view_mode()
        self._root.after_idle(self._set_initial_focus)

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
        self._root.geometry(self._saved_or_default_geometry())
        self._root.configure(background=self._config.background_color)
        self._root.resizable(True, True)
        self._root.minsize(540, 560)
        self._root.columnconfigure(0, weight=1)
        self._root.rowconfigure(0, weight=1)

        self._configure_style()
        self._set_window_icon()
        self._bind_shortcuts()

        container = ttk.Frame(self._root, padding=(18, 16, 18, 14), style="Card.TFrame")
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
        style.configure("Section.TLabelframe", padding=12)
        style.configure("Section.TLabelframe.Label", font=(TEXT_FONT, 10, "bold"))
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
        self._root.bind("<Control-q>", lambda _event: self.close())

    def _build_header(self, parent: ttk.Frame) -> None:
        header = ttk.Frame(parent, style="Card.TFrame")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        header.columnconfigure(0, weight=1)

        ttk.Label(header, text=self._config.app_title, style="Title.TLabel").grid(row=0, column=0, sticky="w")
        subtitle_label = ttk.Label(
            header,
            text="Keeps your Mac awake with small mouse moves and optional key presses. Click Start to turn it on and Stop to turn it off.",
            style="Subtitle.TLabel",
            justify="left",
        )
        subtitle_label.grid(row=1, column=0, sticky="ew", pady=(4, 0))
        self._track_wrap_label(subtitle_label)

    def _build_status_card(self, parent: ttk.Frame) -> None:
        status_frame = ttk.LabelFrame(parent, text="Status", style="Section.TLabelframe")
        status_frame.grid(row=1, column=0, sticky="nsew", pady=(0, 12))
        status_frame.columnconfigure(0, weight=0)
        status_frame.columnconfigure(1, weight=1)
        self._status_frame = status_frame

        self._refresh_status_images(self._status_indicator_size)

        self._status_circle = ttk.Label(status_frame)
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
            row=2, column=1, sticky="w", pady=(14, 0)
        )

    def _build_settings_card(self, parent: ttk.Frame) -> None:
        settings_frame = ttk.LabelFrame(parent, text="Settings", style="Section.TLabelframe")
        settings_frame.grid(row=3, column=0, sticky="nsew", pady=(0, 12))
        settings_frame.columnconfigure(0, weight=1)
        settings_frame.columnconfigure(1, weight=2)
        self._settings_frame = settings_frame

        ttk.Label(settings_frame, text="How active?", style="SectionText.TLabel").grid(row=0, column=0, sticky="w", pady=(0, 8))
        preset_names = [preset.name for preset in self._config.activity_presets]
        self._preset_combo = ttk.Combobox(
            settings_frame,
            textvariable=self._preset_name,
            values=preset_names,
            state="readonly",
            style="Focus.TCombobox",
        )
        self._preset_combo.grid(row=0, column=1, sticky="ew", pady=(0, 8))
        self._preset_combo.bind("<<ComboboxSelected>>", self._on_preset_selected)

        preset_description_label = ttk.Label(
            settings_frame,
            textvariable=self._preset_description,
            style="SectionHint.TLabel",
            justify="left",
        )
        preset_description_label.grid(row=1, column=1, sticky="ew", pady=(0, 10))
        self._track_wrap_label(preset_description_label)

        advanced_frame = ttk.Frame(settings_frame, style="Surface.TFrame")
        advanced_frame.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(4, 0))
        advanced_frame.columnconfigure(0, weight=1)
        advanced_frame.columnconfigure(1, weight=2)
        self._advanced_settings_frame = advanced_frame

        ttk.Label(advanced_frame, text="Theme", style="SectionText.TLabel").grid(row=0, column=0, sticky="w", pady=(0, 8))
        self._theme_combo = ttk.Combobox(
            advanced_frame,
            textvariable=self._theme_mode,
            values=list(self._config.theme_mode_options),
            state="readonly",
        )
        self._theme_combo.grid(row=0, column=1, sticky="ew", pady=(0, 8))
        self._theme_combo.bind("<<ComboboxSelected>>", self._on_theme_selected)

        ttk.Label(advanced_frame, text="Repeat every (seconds)", style="SectionText.TLabel").grid(row=1, column=0, sticky="w", pady=4)
        self._pause_spinbox = ttk.Spinbox(
            advanced_frame,
            from_=self._config.min_pause_seconds,
            to=self._config.max_pause_seconds,
            increment=1.0,
            textvariable=self._pause_seconds,
            width=12,
        )
        self._pause_spinbox.grid(row=1, column=1, sticky="ew", pady=4)

        ttk.Label(advanced_frame, text="Mouse move time (seconds)", style="SectionText.TLabel").grid(row=2, column=0, sticky="w", pady=4)
        self._move_spinbox = ttk.Spinbox(
            advanced_frame,
            from_=self._config.min_move_duration,
            to=self._config.max_move_duration,
            increment=0.05,
            textvariable=self._move_duration,
            width=12,
        )
        self._move_spinbox.grid(row=2, column=1, sticky="ew", pady=4)

        ttk.Label(advanced_frame, text="Keep away from screen edges (pixels)", style="SectionText.TLabel").grid(row=3, column=0, sticky="w", pady=4)
        self._margin_spinbox = ttk.Spinbox(
            advanced_frame,
            from_=self._config.min_margin,
            to=self._config.max_margin,
            increment=5,
            textvariable=self._margin,
            width=12,
        )
        self._margin_spinbox.grid(row=3, column=1, sticky="ew", pady=4)

        self._keyboard_checkbox = ttk.Checkbutton(
            advanced_frame,
            text="Press keys too",
            variable=self._use_keyboard_nudge,
        )
        self._keyboard_checkbox.grid(row=4, column=0, columnspan=2, sticky="w", pady=(10, 4))

        keyboard_hint_label = ttk.Label(
            advanced_frame,
            text="This can help some apps stay active, but it may type into the app you are using.",
            style="SectionHint.TLabel",
            justify="left",
        )
        keyboard_hint_label.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(2, 0))
        self._track_wrap_label(keyboard_hint_label)

        timing_hint_label = ttk.Label(
            advanced_frame,
            text="Example: if this is 15, the app runs once every 15 seconds.",
            style="SectionHint.TLabel",
            justify="left",
        )
        timing_hint_label.grid(row=6, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        self._track_wrap_label(timing_hint_label)

    def _build_actions(self, parent: ttk.Frame) -> None:
        actions = ttk.LabelFrame(parent, text="Controls", style="Section.TLabelframe")
        actions.grid(row=2, column=0, sticky="ew", pady=(0, 12))
        actions.columnconfigure((0, 1, 2), weight=1)
        self._actions_frame = actions

        self._start_button = ttk.Button(actions, text="Start", command=self.start, style="Primary.TButton")
        self._start_button.grid(row=0, column=0, sticky="ew", padx=(0, 6))

        self._stop_button = ttk.Button(actions, text="Stop", command=self.stop, style="Danger.TButton")
        self._stop_button.grid(row=0, column=1, sticky="ew", padx=6)

        self._reset_button = ttk.Button(actions, text="Reset", command=self._reset_settings)
        self._reset_button.grid(row=0, column=2, sticky="ew", padx=(6, 0))

        view_row = ttk.Frame(actions, style="Surface.TFrame")
        view_row.grid(row=1, column=0, columnspan=3, sticky="w", pady=(12, 0))
        ttk.Label(view_row, text="View", style="SectionText.TLabel").grid(row=0, column=0, sticky="w", padx=(0, 10))
        ttk.Radiobutton(view_row, text="Simple", value="Simple", variable=self._view_mode, command=self._apply_view_mode).grid(
            row=0, column=1, sticky="w", padx=(0, 8)
        )
        ttk.Radiobutton(view_row, text="Advanced", value="Advanced", variable=self._view_mode, command=self._apply_view_mode).grid(
            row=0, column=2, sticky="w"
        )

    def _build_footer(self, parent: ttk.Frame) -> None:
        macos_hint_label = ttk.Label(
            parent,
            text=KEEP_AWAKE_HINT,
            style="PageHint.TLabel",
            justify="left",
        )
        macos_hint_label.grid(row=4, column=0, sticky="ew", pady=(0, 8))
        self._track_wrap_label(macos_hint_label)

        footer_label = ttk.Label(
            parent,
            textvariable=self._footer_text,
            style="PageHint.TLabel",
            justify="left",
        )
        footer_label.grid(row=5, column=0, sticky="ew")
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

    def _load_preferences_into_form(self) -> None:
        preset_name = self._preferences.preset_name or self._config.default_preset_name
        self._load_preset(preset_name)

        if self._preferences.pause_seconds is not None:
            self._pause_seconds.set(f"{self._preferences.pause_seconds:g}")
        if self._preferences.move_duration is not None:
            self._move_duration.set(f"{self._preferences.move_duration:g}")
        if self._preferences.margin is not None:
            self._margin.set(str(self._preferences.margin))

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
            use_keyboard_nudge=self._use_keyboard_nudge.get(),
            theme_mode=self._theme_mode.get() or self._config.default_theme_mode,
            advanced_mode=self._view_mode.get() == "Advanced",
        )
        self._preference_store.save(preferences)

    def _saved_or_default_geometry(self) -> str:
        width = self._preferences.window_width or int(self._config.window_size.split("x", maxsplit=1)[0])
        default_height = 440 if not self._preferences.advanced_mode and self._preferences.window_height is None else int(self._config.window_size.split("x", maxsplit=1)[1])
        height = self._preferences.window_height or default_height
        width = max(540, width)
        minimum_height = 560 if self._preferences.advanced_mode else 420
        height = max(minimum_height, height)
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
            self._root.minsize(540, 560)
            if self._reset_button is not None:
                self._reset_button.grid()
            if self._preset_combo is not None:
                self._preset_combo.configure(style="TCombobox")
                self._preset_combo.grid_configure(ipady=0, pady=(0, 8))
            if self._start_button is not None:
                self._start_button.grid_configure(column=0, columnspan=1, padx=(0, 6), ipady=0)
            if self._stop_button is not None:
                self._stop_button.grid_configure(column=1, columnspan=1, padx=6, ipady=0)
            if self._reset_button is not None:
                self._reset_button.grid_configure(column=2, columnspan=1, padx=(6, 0), ipady=0)
        else:
            self._advanced_settings_frame.grid_remove()
            self._root.minsize(540, 420)
            if self._reset_button is not None:
                self._reset_button.grid_remove()
            if self._preset_combo is not None:
                self._preset_combo.configure(style="Focus.TCombobox")
                self._preset_combo.grid_configure(ipady=2, pady=(2, 12))
            if self._start_button is not None:
                self._start_button.grid_configure(column=0, columnspan=1, padx=(0, 8), ipady=2)
            if self._stop_button is not None:
                self._stop_button.grid_configure(column=1, columnspan=1, padx=(8, 0), ipady=1)

        self._apply_responsive_layout(force=True)

    def _set_initial_focus(self) -> None:
        """Focus the main control when the app first opens."""
        if self._view_mode.get() == "Simple" and self._preset_combo is not None:
            self._preset_combo.focus_set()
            return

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
            label="Move length",
            minimum=self._config.min_move_duration,
        )
        margin = self._parse_int(
            self._margin.get(),
            label="Stay away from edges",
            minimum=self._config.min_margin,
        )

        runtime_config = self._config.with_runtime_settings(
            pause_seconds=pause_seconds,
            move_duration=move_duration,
            margin=margin,
            use_keyboard_nudge=self._use_keyboard_nudge.get(),
        )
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
        self._set_input_state(self._pause_spinbox, disabled=is_running)
        self._set_input_state(self._move_spinbox, disabled=is_running)
        self._set_input_state(self._margin_spinbox, disabled=is_running)
        self._set_input_state(self._keyboard_checkbox, disabled=is_running)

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
        keyboard_note = "with key presses" if runtime_config.use_keyboard_nudge else "with mouse only"
        return (
            f"Running in the background {keyboard_note}. "
            f"Repeats every {runtime_config.pause_seconds:g} seconds."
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

        if self._style is None:
            return

        self._style.configure("Card.TFrame", background=palette.page_background)
        self._style.configure("Surface.TFrame", background=palette.surface_background)
        self._style.configure("Title.TLabel", background=palette.page_background, foreground=palette.text_color)
        self._style.configure("Subtitle.TLabel", background=palette.page_background, foreground=palette.secondary_text_color)
        self._style.configure("PageHint.TLabel", background=palette.page_background, foreground=palette.secondary_text_color)
        self._style.configure("SectionText.TLabel", background=palette.surface_background, foreground=palette.text_color)
        self._style.configure("SectionHint.TLabel", background=palette.surface_background, foreground=palette.secondary_text_color)
        self._style.configure("Section.TLabelframe", background=palette.surface_background, bordercolor=palette.surface_border, relief="solid")
        self._style.configure("Section.TLabelframe.Label", background=palette.page_background, foreground=palette.text_color)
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
        self._style.configure("TButton", foreground=palette.text_color)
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
            background=[("disabled", palette.surface_border)],
            foreground=[("disabled", palette.secondary_text_color)],
        )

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
        self._style.configure("Section.TLabelframe", padding=12 + (size_mode * 4))
        self._style.configure("Section.TLabelframe.Label", font=(TEXT_FONT, section_size, "bold"))
        self._style.configure("StatusTitle.TLabel", font=(TEXT_FONT, status_size, "bold"))
        self._style.configure("StatusDetail.TLabel", font=(TEXT_FONT, subtitle_size + 1))
        self._style.configure("Runtime.TLabel", font=(TEXT_FONT, hint_size, "bold"), padding=(12 + (size_mode * 2), 5 + size_mode))
        self._style.configure("TButton", font=(TEXT_FONT, 11 + size_mode), padding=button_padding)
        self._style.configure("Primary.TButton", font=(TEXT_FONT, 11 + size_mode, "bold"), padding=button_padding)
        self._style.configure("Secondary.TButton", font=(TEXT_FONT, 11 + size_mode, "bold"), padding=button_padding)
        self._style.configure("Danger.TButton", font=(TEXT_FONT, 11 + size_mode, "bold"), padding=button_padding)
        self._style.configure("TCombobox", font=(TEXT_FONT, 11 + size_mode), padding=input_padding)
        self._style.configure("Focus.TCombobox", font=(TEXT_FONT, 12 + size_mode, "bold"), padding=(12 + (size_mode * 3), 8 + (size_mode * 2)))
        self._style.configure("TSpinbox", font=(TEXT_FONT, 11 + size_mode), padding=input_padding)
        self._style.configure("TCheckbutton", font=(TEXT_FONT, 11 + size_mode))

    def _apply_scaled_section_spacing(self, size_mode: int) -> None:
        base_pad = 12 + (size_mode * 4)
        is_advanced = self._view_mode.get() == "Advanced"

        if self._status_frame is not None:
            self._status_frame.grid_configure(pady=(0, base_pad))
        if self._actions_frame is not None:
            self._actions_frame.grid_configure(pady=(0, base_pad))
            for button in (self._start_button, self._stop_button, self._reset_button):
                if button is not None:
                    button.grid_configure(ipady=size_mode, padx=(6, 6))
            if self._start_button is not None:
                if is_advanced:
                    self._start_button.grid_configure(column=0, columnspan=1, padx=(0, 8 + (size_mode * 2)), ipady=size_mode)
                else:
                    self._start_button.grid_configure(column=0, columnspan=1, padx=(0, 8 + (size_mode * 2)), ipady=size_mode + 2)
            if self._stop_button is not None:
                if is_advanced:
                    self._stop_button.grid_configure(column=1, columnspan=1, padx=6, ipady=size_mode)
                else:
                    self._stop_button.grid_configure(column=1, columnspan=1, padx=(8 + (size_mode * 2), 0), ipady=size_mode + 1)
            if self._reset_button is not None and is_advanced:
                self._reset_button.grid_configure(column=2, columnspan=1, padx=(8 + (size_mode * 2), 0), ipady=size_mode)
        if self._settings_frame is not None:
            self._settings_frame.grid_configure(pady=(0, base_pad))
            for widget in (self._preset_combo, self._pause_spinbox, self._move_spinbox, self._margin_spinbox):
                if widget is not None:
                    widget.grid_configure(ipady=size_mode)
            if self._preset_combo is not None and not is_advanced:
                self._preset_combo.grid_configure(ipady=size_mode + 2, pady=(2, 12))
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
    def _create_circle_image(diameter: int, color: str) -> ImageTk.PhotoImage:
        image = Image.new("RGBA", (diameter, diameter), (255, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        draw.ellipse((0, 0, diameter, diameter), fill=color)
        return ImageTk.PhotoImage(image)

