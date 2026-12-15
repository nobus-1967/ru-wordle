#!/usr/bin/env python3
"""Native GTK4 and Libadwaita desktop implementation of Russian Wordle."""

from __future__ import annotations

import functools
import json
import os
import random
import sys

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("Pango", "1.0")

from gi.repository import Adw, Gdk, Gio, GLib, Gtk, Pango

APP_ID = "ru.wordle.RuWordle"
APP_VERSION = "1.0.1"
ICON_NAME = "ru-wordle"
WINDOW_TITLE = "Wordle (RU)"
NEW_GAME_LABEL = "Новая игра"
WORD_LENGTH = 5
MAX_ATTEMPTS = 6

DICT_MODES = (
    ("start", "Проверка", "words_start.txt"),
    ("full", "Полный", "words_full.txt"),
)
DICT_KEYS = tuple(item[0] for item in DICT_MODES)
DICT_LABELS = {item[0]: item[1] for item in DICT_MODES}
DICT_FILES = {item[0]: item[2] for item in DICT_MODES}
DEFAULT_DICT_MODE = "start"
LEGACY_DICT_FILENAME = "ru-words.txt"

SCALE_OPTIONS = (75, 100, 125, 150)
DEFAULT_SCALE = 150

FONT_CATEGORIES = (
    ("system", "Системный", ""),
    ("sans", "Sans", "sans-serif"),
    ("serif", "Serif", "serif"),
    ("mono", "Monospace", "monospace"),
)
FONT_KEYS = tuple(item[0] for item in FONT_CATEGORIES)
FONT_FALLBACK_CSS = {item[0]: item[2] for item in FONT_CATEGORIES}
CUSTOM_FONT_KEYS = ("sans", "serif", "mono")

FALLBACK_STRICT = (
    "БРЮКИ",
    "ВРЕМЯ",
    "ГОРОД",
    "ЗЕМЛЯ",
    "КЛЁСТ",
    "КНИГА",
    "КОПЬЁ",
    "МЕСТО",
    "ОКЕАН",
    "ПРАВО",
    "ПЧЕЛА",
    "САНКИ",
    "СЛОВО",
    "СУТКИ",
)

KEYBOARD_LAYOUTS = {
    False: (
        tuple("ЙЦУКЕНГШЩЗХЪ"),
        tuple("ФЫВАПРОЛДЖЭ"),
        ("ВВОД", *tuple("ЯЧСМИТЬБЮ"), "⌫"),
    ),
    True: (
        tuple("ЙЦУКЕНГШЩЗХЪ"),
        tuple("ФЫВАПРОЛДЖЭЁ"),
        ("ВВОД", *tuple("ЯЧСМИТЬБЮ"), "⌫"),
    ),
}

THEME_MODES = ("system", "light", "dark")

STATIC_CSS = """
.tile {
    font-weight: bold;
    border-style: solid;
    border-color: alpha(@window_fg_color, 0.25);
}
.tile-filled {
    border-color: alpha(@window_fg_color, 0.55);
}
.tile-correct {
    background-color: #538d4e;
    border-color: #538d4e;
    color: #ffffff;
}
.tile-present {
    background-color: #b59f3b;
    border-color: #b59f3b;
    color: #ffffff;
}
.tile-absent {
    background-color: #c0392b;
    border-color: #c0392b;
    color: #ffffff;
}
.key-btn {
    font-weight: bold;
}
.stat-num {
    font-size: 26px;
    font-weight: bold;
}
.stat-lbl {
    font-size: 12px;
    opacity: 0.75;
}
.bar-fill {
    background-color: #538d4e;
    color: #ffffff;
    border-radius: 4px;
    padding: 2px 8px;
    font-weight: bold;
    font-size: 13px;
}
.bar-empty {
    background-color: alpha(@window_fg_color, 0.15);
    border-radius: 4px;
    padding: 2px 8px;
    font-weight: bold;
    font-size: 13px;
}
"""


def build_dynamic_css(scale_percent: int, font_key: str, custom_family: str = "") -> str:
    """Return CSS rules for the requested UI scale, font category, and family."""
    factor = scale_percent / 100.0
    tile_font = max(12, round(26 * factor))
    tile_border = max(1, round(2 * factor))
    tile_radius = max(4, round(6 * factor))
    tile_size = max(32, round(54 * factor))

    key_font = max(10, round(14 * factor))
    key_pad_v = max(3, round(8 * factor))
    key_pad_h = max(2, round(3 * factor))
    key_min_w = max(20, round(30 * factor))
    key_min_h = max(28, round(44 * factor))
    key_radius = max(4, round(6 * factor))

    header_btn_font = max(11, round(14 * factor))
    header_btn_pad_v = max(3, round(6 * factor))
    header_btn_pad_h = max(5, round(10 * factor))
    header_icon_size = max(12, round(16 * factor))
    toast_font = max(11, round(15 * factor))

    fallback = FONT_FALLBACK_CSS.get(font_key, "")
    if font_key in CUSTOM_FONT_KEYS and custom_family:
        escaped = custom_family.replace('"', '\\"')
        font_stack = f'"{escaped}", {fallback}'
    else:
        font_stack = fallback

    font_rule = f"* {{ font-family: {font_stack}; }}" if font_stack else ""

    return f"""
{font_rule}
.tile {{
    font-size: {tile_font}px;
    border-width: {tile_border}px;
    border-radius: {tile_radius}px;
    min-width: {tile_size}px;
    min-height: {tile_size}px;
}}
.key-btn {{
    font-size: {key_font}px;
    padding: {key_pad_v}px {key_pad_h}px;
    min-width: {key_min_w}px;
    min-height: {key_min_h}px;
    border-radius: {key_radius}px;
}}
headerbar button {{
    font-size: {header_btn_font}px;
    padding: {header_btn_pad_v}px {header_btn_pad_h}px;
}}
headerbar .app-title {{
    font-size: {header_btn_font}px;
}}
headerbar image {{
    -gtk-icon-size: {header_icon_size}px;
}}
toast label {{
    font-size: {toast_font}px;
}}
"""


def is_serif_family(name_lower: str) -> bool:
    """Return True when a lowercase font family name looks like a serif face."""
    serif_markers = (
        "serif",
        "times",
        "georgia",
        "garamond",
        "palatino",
        "baskerville",
        "book",
        "century",
        "cambria",
        "constantia",
        "charter",
        "merriweather",
        "playfair",
        "lora",
        "pt serif",
        "noto serif",
        "liberation serif",
        "dejavu serif",
        "droid serif",
        "free serif",
        "freeserif",
        "nimbus roman",
        "urw bookman",
        "c059",
        "p052",
        "schoolbook",
        "antiqua",
        "slab",
        "bitter",
        "arvo",
        "rockwell",
    )
    return any(marker in name_lower for marker in serif_markers)


def font_matches_category(category: str, item: object) -> bool:
    """Check whether a Pango font family or face belongs to a font category."""
    if isinstance(item, Pango.FontFamily):
        family = item
    elif isinstance(item, Pango.FontFace):
        family = item.get_family()
    else:
        return True

    is_monospace = family.is_monospace()
    if category == "mono":
        return is_monospace
    if is_monospace:
        return False

    is_serif = is_serif_family(family.get_name().lower())
    if category == "serif":
        return is_serif
    if category == "sans":
        return not is_serif
    return True


def normalize_word(word: str, strict_yo: bool = False) -> str:
    """Return uppercase Cyrillic text, folding or preserving the letter Yo."""
    cleaned = word.strip().upper()
    return cleaned if strict_yo else cleaned.replace("Ё", "Е")


class ConfigManager:
    """Load, validate, and persist user preferences in a JSON file."""

    def __init__(self, config_path: str) -> None:
        """Initialize the manager with the configuration file path."""
        self.config_path = config_path
        self.data = self._load()

    @staticmethod
    def _defaults() -> dict:
        """Return a fresh dictionary of default preference values."""
        return {
            "dict_mode": DEFAULT_DICT_MODE,
            "strict_yo": False,
            "theme": "system",
            "scale": DEFAULT_SCALE,
            "font": "system",
            "font_families": {key: "" for key in CUSTOM_FONT_KEYS},
        }

    def _load(self) -> dict:
        """Read preferences from disk, falling back to safe defaults on errors."""
        config = self._defaults()
        if not os.path.exists(self.config_path):
            return config
        try:
            with open(self.config_path, encoding="utf-8") as handle:
                raw = json.load(handle)
            if not isinstance(raw, dict):
                return config

            if raw.get("dict_mode") in DICT_KEYS:
                config["dict_mode"] = raw["dict_mode"]
            config["strict_yo"] = bool(raw.get("strict_yo", False))
            if raw.get("theme") in THEME_MODES:
                config["theme"] = raw["theme"]
            scale_value = int(raw.get("scale", DEFAULT_SCALE))
            if scale_value in SCALE_OPTIONS:
                config["scale"] = scale_value
            if raw.get("font") in FONT_KEYS:
                config["font"] = raw["font"]

            families = raw.get("font_families", {})
            if isinstance(families, dict):
                for key in CUSTOM_FONT_KEYS:
                    value = families.get(key, "")
                    if isinstance(value, str):
                        config["font_families"][key] = value.strip()
        except (OSError, TypeError, ValueError):
            return self._defaults()
        return config

    def _save(self) -> None:
        """Write current preferences to disk, ignoring unavailable storage."""
        try:
            os.makedirs(os.path.dirname(os.path.abspath(self.config_path)), exist_ok=True)
            with open(self.config_path, "w", encoding="utf-8") as handle:
                json.dump(self.data, handle, ensure_ascii=False, indent=2)
        except OSError:
            pass

    @property
    def dict_mode(self) -> str:
        """Return the selected dictionary mode."""
        return self.data["dict_mode"]

    @dict_mode.setter
    def dict_mode(self, value: str) -> None:
        """Set and persist the selected dictionary mode when it is known."""
        if value in DICT_KEYS:
            self.data["dict_mode"] = value
            self._save()

    @property
    def strict_yo(self) -> bool:
        """Return whether Yo and Ye are treated as distinct letters."""
        return self.data["strict_yo"]

    @strict_yo.setter
    def strict_yo(self, value: bool) -> None:
        """Set and persist the strict Yo mode flag."""
        self.data["strict_yo"] = bool(value)
        self._save()

    @property
    def theme(self) -> str:
        """Return the configured color theme."""
        return self.data["theme"]

    @theme.setter
    def theme(self, value: str) -> None:
        """Set and persist the color theme when it is supported."""
        if value in THEME_MODES:
            self.data["theme"] = value
            self._save()

    @property
    def scale(self) -> int:
        """Return the configured interface scale percentage."""
        return self.data["scale"]

    @scale.setter
    def scale(self, value: int) -> None:
        """Set and persist the interface scale when it is supported."""
        int_value = int(value)
        if int_value in SCALE_OPTIONS:
            self.data["scale"] = int_value
            self._save()

    @property
    def font(self) -> str:
        """Return the selected font category key."""
        return self.data["font"]

    @font.setter
    def font(self, value: str) -> None:
        """Set and persist the font category when it is known."""
        if value in FONT_KEYS:
            self.data["font"] = value
            self._save()

    def get_font_family(self, category: str) -> str:
        """Return the saved custom font family for a category."""
        return self.data["font_families"].get(category, "")

    def set_font_family(self, category: str, family_name: str) -> None:
        """Save a custom font family for a supported category."""
        if category in CUSTOM_FONT_KEYS:
            self.data["font_families"][category] = family_name.strip()
            self._save()


class DictionaryManager:
    """Load five-letter word lists and build lookup sets for both Yo modes."""

    def __init__(self, search_dirs: tuple[str, ...]) -> None:
        """Load dictionaries from the supplied search directories."""
        self.buckets = self._load_all(search_dirs)

    @staticmethod
    def _read_base_words(path: str | None) -> list[str]:
        """Read unique five-letter words with preserved Yo from a UTF-8 file."""
        if not path or not os.path.exists(path):
            return []
        with open(path, encoding="utf-8") as handle:
            words = {
                normalize_word(line, strict_yo=True)
                for line in handle
                if len(line.strip()) == WORD_LENGTH
            }
        return sorted(words)

    @staticmethod
    def _build_bucket(strict_words: list[str]) -> dict:
        """Build strict and merged word lists together with lookup sets."""
        merged_words = sorted({normalize_word(word) for word in strict_words})
        return {
            "strict_words": strict_words,
            "merged_words": merged_words,
            "strict_set": set(strict_words),
            "merged_set": set(merged_words),
        }

    @staticmethod
    def _find_file(search_dirs: tuple[str, ...], filename: str) -> str | None:
        """Return the first existing path for filename across search_dirs."""
        for directory in search_dirs:
            candidate = os.path.join(directory, filename)
            if os.path.exists(candidate):
                return candidate
        return None

    def _load_all(self, search_dirs: tuple[str, ...]) -> dict:
        """Load both dictionaries with legacy and built-in fallback support."""
        fallback_words = sorted({word for word in FALLBACK_STRICT if len(word) == WORD_LENGTH})
        legacy_path = self._find_file(search_dirs, LEGACY_DICT_FILENAME)
        legacy_words = self._read_base_words(legacy_path) if legacy_path else []

        loaded_words = {
            mode_key: self._read_base_words(self._find_file(search_dirs, filename))
            for mode_key, _label, filename in DICT_MODES
        }
        default_words = (
            loaded_words.get("start")
            or loaded_words.get("full")
            or legacy_words
            or fallback_words
        )

        return {
            mode_key: self._build_bucket(loaded_words[mode_key] or default_words)
            for mode_key in DICT_KEYS
        }

    def word_count(self, dict_mode: str, strict_yo: bool) -> int:
        """Return the number of words for a dictionary mode and Yo setting."""
        bucket = self.buckets.get(dict_mode) or self.buckets[DEFAULT_DICT_MODE]
        key = "strict_words" if strict_yo else "merged_words"
        return len(bucket[key])

    def active_words(self, dict_mode: str, strict_yo: bool) -> list[str]:
        """Return the sorted active word list for a dictionary mode and Yo setting."""
        bucket = self.buckets.get(dict_mode) or self.buckets[DEFAULT_DICT_MODE]
        return bucket["strict_words"] if strict_yo else bucket["merged_words"]

    def pick_target(self, dict_mode: str, strict_yo: bool) -> str:
        """Choose a random secret word from the active dictionary."""
        return random.choice(self.active_words(dict_mode, strict_yo))

    def is_valid_guess(self, word: str, dict_mode: str, strict_yo: bool) -> bool:
        """Report whether a guess exists in the active dictionary lookup set."""
        bucket = self.buckets.get(dict_mode) or self.buckets[DEFAULT_DICT_MODE]
        word_set = bucket["strict_set"] if strict_yo else bucket["merged_set"]
        return word in word_set


class StatsManager:
    """Track, persist, and reset player game statistics."""

    def __init__(self, stats_path: str) -> None:
        """Initialize the manager with the statistics file path."""
        self.stats_path = stats_path
        self.data = self._load()

    @staticmethod
    def _defaults() -> dict:
        """Return an empty statistics structure."""
        return {
            "played": 0,
            "wins": 0,
            "current_streak": 0,
            "max_streak": 0,
            "guesses": {str(i): 0 for i in range(1, MAX_ATTEMPTS + 1)},
        }

    def _load(self) -> dict:
        """Read statistics from disk, falling back to defaults on errors."""
        stats = self._defaults()
        if not os.path.exists(self.stats_path):
            return stats
        try:
            with open(self.stats_path, encoding="utf-8") as handle:
                raw = json.load(handle)
            if not isinstance(raw, dict):
                return stats
            for key in ("played", "wins", "current_streak", "max_streak"):
                stats[key] = int(raw.get(key, 0))
            guesses = raw.get("guesses", {})
            if isinstance(guesses, dict):
                for key in stats["guesses"]:
                    stats["guesses"][key] = int(guesses.get(key, 0))
        except (OSError, TypeError, ValueError):
            return self._defaults()
        return stats

    def _save(self) -> None:
        """Write current statistics to disk, ignoring unavailable storage."""
        try:
            os.makedirs(os.path.dirname(os.path.abspath(self.stats_path)), exist_ok=True)
            with open(self.stats_path, "w", encoding="utf-8") as handle:
                json.dump(self.data, handle, ensure_ascii=False, indent=2)
        except OSError:
            pass

    def record_game(self, won: bool, attempts: int = 0) -> None:
        """Record a finished round and persist the updated counters."""
        self.data["played"] += 1
        if won:
            self.data["wins"] += 1
            self.data["current_streak"] += 1
            self.data["max_streak"] = max(self.data["max_streak"], self.data["current_streak"])
            attempt_key = str(attempts)
            if attempt_key in self.data["guesses"]:
                self.data["guesses"][attempt_key] += 1
        else:
            self.data["current_streak"] = 0
        self._save()

    def reset(self) -> None:
        """Reset all statistics counters and persist the empty structure."""
        self.data = self._defaults()
        self._save()


class WordleApp(Adw.Application):
    """Controller for the Wordle interface, input handling, and dialogs."""

    def __init__(self) -> None:
        """Initialize services, directories, and board state."""
        super().__init__(application_id=APP_ID)
        script_dir = os.path.dirname(os.path.realpath(__file__))
        self.user_data_dir = os.path.join(GLib.get_user_data_dir(), "ru-wordle")

        self.config = ConfigManager(os.path.join(self.user_data_dir, "config.json"))
        self.stats = StatsManager(os.path.join(self.user_data_dir, "stats.json"))
        self.dictionaries = DictionaryManager(
            (script_dir, self.user_data_dir, "/usr/share/ru-wordle")
        )

        self.target = ""
        self.row = 0
        self.col = 0
        self.grid_data = [[""] * WORD_LENGTH for _ in range(MAX_ATTEMPTS)]
        self.game_over = False

        self.tiles: list[list[Gtk.Label]] = []
        self.key_buttons: dict[str, Gtk.Button] = {}
        self.board_grid: Gtk.Grid | None = None
        self.main_box: Gtk.Box | None = None
        self.keyboard_container: Gtk.Box | None = None
        self.kb_box: Gtk.Box | None = None
        self.kb_rows_boxes: list[Gtk.Box] = []
        self.toast_overlay: Adw.ToastOverlay | None = None
        self.dynamic_css_provider: Gtk.CssProvider | None = None

        self.add_main_option(
            "version",
            ord("v"),
            GLib.OptionFlags.NONE,
            GLib.OptionArg.NONE,
            "Show application version and exit",
            None,
        )

    def do_handle_local_options(self, options: GLib.OptionDict) -> int:
        """Print the application version for --version and exit early."""
        if options.contains("version"):
            print(f"Wordle (RU) {APP_VERSION}")
            return 0
        return -1

    def do_startup(self) -> None:
        """Register application-level actions during startup."""
        Adw.Application.do_startup(self)
        about_action = Gio.SimpleAction.new("about", None)
        about_action.connect("activate", self._on_about_action)
        self.add_action(about_action)

    def do_activate(self) -> None:
        """Apply appearance settings, build the window, and present it."""
        self._apply_theme()
        self._load_css()
        window = self.props.active_window
        if not window:
            window = self._build_main_window()
        self._apply_appearance(resize_window=True)
        self.reset_game()
        window.present()

    def _apply_theme(self) -> None:
        """Apply the configured color scheme through AdwStyleManager."""
        style_manager = Adw.StyleManager.get_default()
        mapping = {
            "system": Adw.ColorScheme.DEFAULT,
            "light": Adw.ColorScheme.FORCE_LIGHT,
            "dark": Adw.ColorScheme.FORCE_DARK,
        }
        style_manager.set_color_scheme(mapping.get(self.config.theme, Adw.ColorScheme.DEFAULT))

    def _load_css(self) -> None:
        """Register static and dynamic CSS providers for the default display."""
        display = Gdk.Display.get_default()
        base_provider = Gtk.CssProvider()
        base_provider.load_from_data(STATIC_CSS.encode("utf-8"))
        Gtk.StyleContext.add_provider_for_display(
            display,
            base_provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )

        self.dynamic_css_provider = Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_display(
            display,
            self.dynamic_css_provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 1,
        )

    def _build_main_window(self) -> Adw.ApplicationWindow:
        """Construct the primary application window and its child widgets."""
        window = Adw.ApplicationWindow(application=self)
        window.set_title(WINDOW_TITLE)
        window.set_icon_name(ICON_NAME)

        factor = self.config.scale / 100.0
        window.set_default_size(round(470 * factor), round(660 * factor))

        self.toast_overlay = Adw.ToastOverlay()
        toolbar_view = Adw.ToolbarView()
        toolbar_view.add_top_bar(self._build_header_bar())

        self.main_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        self.board_grid = self._build_board_grid()
        self.main_box.append(self.board_grid)

        self.keyboard_container = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            valign=Gtk.Align.END,
            vexpand=True,
        )
        self._rebuild_keyboard()
        self.main_box.append(self.keyboard_container)

        key_controller = Gtk.EventControllerKey()
        key_controller.connect("key-pressed", self._on_hardware_key)
        window.add_controller(key_controller)

        toolbar_view.set_content(self.main_box)
        self.toast_overlay.set_child(toolbar_view)
        window.set_content(self.toast_overlay)
        return window

    def _build_header_bar(self) -> Adw.HeaderBar:
        """Create the header bar with title, game actions, and menus."""
        header = Adw.HeaderBar()

        title_label = Gtk.Label(label=WINDOW_TITLE)
        title_label.add_css_class("app-title")
        header.set_title_widget(title_label)

        new_button = Gtk.Button(label=NEW_GAME_LABEL)
        new_button.connect("clicked", self._on_new_game_clicked)
        header.pack_start(new_button)

        menu = Gio.Menu()
        menu.append("О приложении", "app.about")
        menu_button = Gtk.MenuButton(
            icon_name="open-menu-symbolic",
            menu_model=menu,
            tooltip_text="Меню",
        )
        header.pack_end(menu_button)

        stats_button = Gtk.Button(
            icon_name="view-list-bullet-symbolic",
            tooltip_text="Статистика",
        )
        stats_button.connect("clicked", self._on_stats_clicked)
        header.pack_end(stats_button)

        settings_button = Gtk.Button(
            icon_name="emblem-system-symbolic",
            tooltip_text="Настройки",
        )
        settings_button.connect("clicked", self._on_settings_clicked)
        header.pack_end(settings_button)

        return header

    def _on_new_game_clicked(self, _button: Gtk.Button) -> None:
        """Start a new round when the new game button is clicked."""
        self.reset_game()

    def _on_stats_clicked(self, _button: Gtk.Button) -> None:
        """Open the statistics dialog from the header bar."""
        window = self.props.active_window
        if window:
            self._show_stats_dialog(window)

    def _on_settings_clicked(self, _button: Gtk.Button) -> None:
        """Open the settings dialog from the header bar."""
        window = self.props.active_window
        if window:
            self._show_settings_dialog(window)

    def _on_about_action(self, _action: Gio.SimpleAction, _param: object) -> None:
        """Present the Adwaita about window with the current version."""
        about = Adw.AboutWindow(
            transient_for=self.props.active_window,
            application_name=WINDOW_TITLE,
            application_icon=ICON_NAME,
            version=APP_VERSION,
            developer_name="nobus-1967",
            license_type=Gtk.License.MIT_X11,
            website="https://github.com/nobus-1967/ru-wordle",
            comments="Игра Wordle на русском языке (GTK4 / Libadwaita).",
        )
        about.present()

    def _apply_appearance(self, resize_window: bool = False) -> None:
        """Apply the configured scale, font family, spacing, and window size."""
        scale_percent = self.config.scale
        factor = scale_percent / 100.0

        if self.dynamic_css_provider:
            font_key = self.config.font
            custom_family = self.config.get_font_family(font_key)
            css_text = build_dynamic_css(scale_percent, font_key, custom_family)
            self.dynamic_css_provider.load_from_data(css_text.encode("utf-8"))

        if self.main_box:
            self.main_box.set_spacing(max(8, round(18 * factor)))
            self.main_box.set_margin_top(max(6, round(16 * factor)))
            self.main_box.set_margin_bottom(max(6, round(16 * factor)))
            self.main_box.set_margin_start(max(6, round(12 * factor)))
            self.main_box.set_margin_end(max(6, round(12 * factor)))

        if self.board_grid:
            gap = max(3, round(6 * factor))
            self.board_grid.set_row_spacing(gap)
            self.board_grid.set_column_spacing(gap)

        if self.kb_box:
            self.kb_box.set_spacing(max(3, round(6 * factor)))

        row_gap = max(2, round(4 * factor))
        for row_box in self.kb_rows_boxes:
            row_box.set_spacing(row_gap)

        window = self.props.active_window
        if resize_window and window and not window.is_maximized():
            window.set_default_size(round(470 * factor), round(660 * factor))

    def _build_board_grid(self) -> Gtk.Grid:
        """Create the six-by-five grid of letter tiles."""
        grid = Gtk.Grid(row_spacing=6, column_spacing=6, halign=Gtk.Align.CENTER)
        self.tiles = []
        for row in range(MAX_ATTEMPTS):
            row_tiles = []
            for column in range(WORD_LENGTH):
                tile = Gtk.Label(label="")
                tile.add_css_class("tile")
                grid.attach(tile, column, row, 1, 1)
                row_tiles.append(tile)
            self.tiles.append(row_tiles)
        return grid

    def _rebuild_keyboard(self) -> None:
        """Render the on-screen keyboard for the current Yo mode and scale."""
        if not self.keyboard_container:
            return
        while child := self.keyboard_container.get_first_child():
            self.keyboard_container.remove(child)

        factor = self.config.scale / 100.0
        self.kb_box = Gtk.Box(
            orientation=Gtk.Orientation.VERTICAL,
            spacing=max(3, round(6 * factor)),
        )
        self.kb_rows_boxes = []
        self.key_buttons = {}
        layout = KEYBOARD_LAYOUTS[self.config.strict_yo]
        row_gap = max(2, round(4 * factor))

        for key_row in layout:
            row_box = Gtk.Box(
                orientation=Gtk.Orientation.HORIZONTAL,
                spacing=row_gap,
                halign=Gtk.Align.CENTER,
            )
            for key in key_row:
                button = Gtk.Button(label=key)
                button.add_css_class("key-btn")
                button.set_can_focus(False)
                button.connect("clicked", self._on_key_button_clicked, key)
                row_box.append(button)
                if len(key) == 1 and key != "⌫":
                    self.key_buttons[key] = button
            self.kb_box.append(row_box)
            self.kb_rows_boxes.append(row_box)

        self.keyboard_container.append(self.kb_box)

    def _on_key_button_clicked(self, _button: Gtk.Button, key: str) -> None:
        """Process input from a clicked on-screen key."""
        self._handle_input(key)

    def _notify(self, text: str) -> None:
        """Show a transient toast message."""
        if self.toast_overlay:
            self.toast_overlay.add_toast(Adw.Toast.new(text))

    def reset_game(self) -> None:
        """Clear the board and keyboard, then pick a new secret word."""
        self.target = self.dictionaries.pick_target(
            self.config.dict_mode, self.config.strict_yo
        )
        self.row = 0
        self.col = 0
        self.game_over = False
        self.grid_data = [[""] * WORD_LENGTH for _ in range(MAX_ATTEMPTS)]

        tile_classes = ("tile-filled", "tile-correct", "tile-present", "tile-absent")
        for row in range(MAX_ATTEMPTS):
            for column in range(WORD_LENGTH):
                tile = self.tiles[row][column]
                tile.set_label("")
                for css_class in tile_classes:
                    tile.remove_css_class(css_class)

        key_classes = ("tile-correct", "tile-present", "tile-absent")
        for button in self.key_buttons.values():
            for css_class in key_classes:
                button.remove_css_class(css_class)

    def _on_hardware_key(
        self, _controller: Gtk.EventControllerKey, keyval: int, _keycode: int, _state: int
    ) -> bool:
        """Translate hardware keyboard events into game input."""
        if keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter):
            self._handle_input("ВВОД")
            return True
        if keyval == Gdk.KEY_BackSpace:
            self._handle_input("⌫")
            return True
        codepoint = Gdk.keyval_to_unicode(keyval)
        if codepoint:
            character = normalize_word(chr(codepoint), strict_yo=self.config.strict_yo)
            if character in self.key_buttons:
                self._handle_input(character)
                return True
        return False

    def _handle_input(self, key: str) -> None:
        """Process a letter, backspace, or guess submission."""
        if self.game_over:
            return
        if key == "⌫":
            self._delete_last_letter()
        elif key == "ВВОД":
            self._submit_row()
        elif len(key) == 1 and self.col < WORD_LENGTH:
            self._append_letter(key)

    def _delete_last_letter(self) -> None:
        """Remove the most recently entered letter from the active row."""
        if self.col > 0:
            self.col -= 1
            self.grid_data[self.row][self.col] = ""
            tile = self.tiles[self.row][self.col]
            tile.set_label("")
            tile.remove_css_class("tile-filled")

    def _append_letter(self, letter: str) -> None:
        """Place a letter into the next free tile of the active row."""
        self.grid_data[self.row][self.col] = letter
        tile = self.tiles[self.row][self.col]
        tile.set_label(letter)
        tile.add_css_class("tile-filled")
        self.col += 1

    @staticmethod
    def _evaluate_guess(guess: str, target: str) -> list[str]:
        """Return CSS status classes for every letter of a guess."""
        statuses = ["tile-absent"] * WORD_LENGTH
        remaining = list(target)

        for index in range(WORD_LENGTH):
            if guess[index] == remaining[index]:
                statuses[index] = "tile-correct"
                remaining[index] = None

        for index in range(WORD_LENGTH):
            if statuses[index] == "tile-absent" and guess[index] in remaining:
                statuses[index] = "tile-present"
                remaining[remaining.index(guess[index])] = None

        return statuses

    def _update_key_style(self, letter: str, status: str) -> None:
        """Apply a keyboard status without downgrading a stronger match."""
        button = self.key_buttons.get(letter)
        if not button:
            return
        if status == "tile-correct":
            button.remove_css_class("tile-present")
            button.remove_css_class("tile-absent")
            button.add_css_class("tile-correct")
        elif status == "tile-present" and not button.has_css_class("tile-correct"):
            button.remove_css_class("tile-absent")
            button.add_css_class("tile-present")
        elif status == "tile-absent" and not (
            button.has_css_class("tile-correct") or button.has_css_class("tile-present")
        ):
            button.add_css_class("tile-absent")

    def _submit_row(self) -> None:
        """Validate and score the active row, then check for game end."""
        if self.col < WORD_LENGTH:
            self._notify("Введите слово из 5 букв")
            return

        guess = "".join(self.grid_data[self.row])
        if not self.dictionaries.is_valid_guess(
            guess,
            dict_mode=self.config.dict_mode,
            strict_yo=self.config.strict_yo,
        ):
            self._notify("Слова нет в словаре")
            return

        statuses = self._evaluate_guess(guess, self.target)
        for index, status in enumerate(statuses):
            tile = self.tiles[self.row][index]
            tile.remove_css_class("tile-filled")
            tile.add_css_class(status)
            self._update_key_style(guess[index], status)

        if guess == self.target:
            self.game_over = True
            self.stats.record_game(won=True, attempts=self.row + 1)
            self._notify("Победа! Слово отгадано")
            GLib.timeout_add(900, self._open_stats_delayed)
            return

        self.row += 1
        self.col = 0
        if self.row == MAX_ATTEMPTS:
            self.game_over = True
            self.stats.record_game(won=False)
            self._notify(f"Загаданное слово: {self.target}")
            GLib.timeout_add(1100, self._open_stats_delayed)

    def _open_stats_delayed(self) -> bool:
        """Open statistics after the end-of-round delay."""
        window = self.props.active_window
        if window:
            self._show_stats_dialog(window)
        return False

    def _build_dict_model(self) -> Gtk.StringList:
        """Build labels for the dictionary selector with live word counts."""
        strict_yo = self.config.strict_yo
        labels = [
            f"{label} ({self.dictionaries.word_count(key, strict_yo)} слов)"
            for key, label, _filename in DICT_MODES
        ]
        return Gtk.StringList.new(labels)

    def _sync_mode_subtitle(self, mode_row: Adw.SwitchRow) -> None:
        """Refresh the Yo-mode subtitle with the active dictionary word count."""
        count = self.dictionaries.word_count(self.config.dict_mode, self.config.strict_yo)
        mode_row.set_subtitle(
            f"Выкл.: Е и Ё взаимозаменяемы. Вкл.: добавляется клавиша Ё ({count} слов)."
        )

    def _on_dict_selected(
        self, row: Adw.ComboRow, _param: object, mode_row: Adw.SwitchRow
    ) -> None:
        """Apply a dictionary change and restart the round."""
        index = row.get_selected()
        if not 0 <= index < len(DICT_KEYS):
            return
        selected_mode = DICT_KEYS[index]
        if selected_mode == self.config.dict_mode:
            return
        self.config.dict_mode = selected_mode
        self._sync_mode_subtitle(mode_row)
        self.reset_game()
        self._notify(f"Выбран: {DICT_LABELS[selected_mode]}. Начата новая игра")

    def _on_mode_toggled(
        self,
        row: Adw.SwitchRow,
        _param: object,
        dict_row: Adw.ComboRow,
        mode_row: Adw.SwitchRow,
    ) -> None:
        """Apply a Yo-mode change, rebuild the keyboard, and restart the round."""
        enabled = row.get_active()
        if enabled == self.config.strict_yo:
            return
        self.config.strict_yo = enabled
        current_index = DICT_KEYS.index(self.config.dict_mode)
        dict_row.set_model(self._build_dict_model())
        dict_row.set_selected(current_index)
        self._sync_mode_subtitle(mode_row)
        self._rebuild_keyboard()
        self.reset_game()
        label = "Строгий (Е ≠ Ё)" if enabled else "Стандартный (Е = Ё)"
        self._notify(f"Режим: {label}. Начата новая игра")

    def _on_theme_selected(self, row: Adw.ComboRow, _param: object) -> None:
        """Apply a theme change from the settings dialog."""
        index = row.get_selected()
        if 0 <= index < len(THEME_MODES):
            selected_theme = THEME_MODES[index]
            if selected_theme != self.config.theme:
                self.config.theme = selected_theme
                self._apply_theme()

    def _on_scale_selected(self, row: Adw.ComboRow, _param: object) -> None:
        """Apply an interface scale change from the settings dialog."""
        index = row.get_selected()
        if 0 <= index < len(SCALE_OPTIONS):
            selected_scale = SCALE_OPTIONS[index]
            if selected_scale != self.config.scale:
                self.config.scale = selected_scale
                self._apply_appearance(resize_window=True)

    def _build_font_picker(
        self, category: str, title: str, fallback_css: str
    ) -> Gtk.FontDialogButton:
        """Create a filtered font picker button for one font category."""
        font_dialog = Gtk.FontDialog(title=title)
        font_filter = Gtk.CustomFilter.new(functools.partial(font_matches_category, category))
        font_dialog.set_filter(font_filter)

        picker = Gtk.FontDialogButton(dialog=font_dialog)
        picker.set_level(Gtk.FontLevel.FAMILY)
        picker.set_use_font(True)
        picker.set_use_size(False)
        picker.set_tooltip_text(f"Выбрать системный шрифт ({title})")

        family = self.config.get_font_family(category)
        description = Pango.FontDescription.from_string(family or fallback_css)
        picker.set_font_desc(description)
        picker.connect("notify::font-desc", self._on_font_desc_changed, category)
        return picker

    def _on_font_desc_changed(
        self, button: Gtk.FontDialogButton, _param: object, category: str
    ) -> None:
        """Save and apply a newly selected font family."""
        description = button.get_font_desc()
        if not description:
            return
        family = description.get_family() or ""
        self.config.set_font_family(category, family)
        if self.config.font == category:
            self._apply_appearance()

    def _sync_font_pickers(self, font_pickers: dict[str, Gtk.FontDialogButton]) -> None:
        """Show only the font picker belonging to the active category."""
        for category, picker in font_pickers.items():
            picker.set_visible(category == self.config.font)

    def _on_font_category_selected(
        self, dropdown: Gtk.DropDown, _param: object, font_pickers: dict
    ) -> None:
        """Apply a font category change and refresh the visible picker."""
        index = dropdown.get_selected()
        if 0 <= index < len(FONT_KEYS):
            selected_font = FONT_KEYS[index]
            if selected_font != self.config.font:
                self.config.font = selected_font
                self._apply_appearance()
        self._sync_font_pickers(font_pickers)

    def _show_settings_dialog(self, parent: Gtk.Window) -> None:
        """Display settings for dictionary, Yo mode, theme, scale, and font."""
        dialog = Adw.Window(transient_for=parent, modal=True, title="Настройки")
        dialog.set_default_size(520, 520)

        toolbar_view = Adw.ToolbarView()
        toolbar_view.add_top_bar(Adw.HeaderBar())

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        box.set_margin_top(16)
        box.set_margin_bottom(20)
        box.set_margin_start(16)
        box.set_margin_end(16)

        mode_group = Adw.PreferencesGroup(title="Режим игры и словаря")
        dict_row = Adw.ComboRow(title="Словарь")
        dict_row.set_model(self._build_dict_model())
        dict_row.set_selected(DICT_KEYS.index(self.config.dict_mode))

        mode_row = Adw.SwitchRow(title="Строгий режим (Е ≠ Ё)")
        mode_row.set_active(self.config.strict_yo)
        self._sync_mode_subtitle(mode_row)

        dict_row.connect("notify::selected", self._on_dict_selected, mode_row)
        mode_row.connect("notify::active", self._on_mode_toggled, dict_row, mode_row)
        mode_group.add(dict_row)
        mode_group.add(mode_row)
        box.append(mode_group)

        appearance_group = Adw.PreferencesGroup(title="Оформление и шрифт")

        theme_row = Adw.ComboRow(title="Тема интерфейса")
        theme_row.set_model(Gtk.StringList.new(["Системная", "Светлая", "Тёмная"]))
        theme_row.set_selected(THEME_MODES.index(self.config.theme))
        theme_row.connect("notify::selected", self._on_theme_selected)
        appearance_group.add(theme_row)

        scale_row = Adw.ComboRow(
            title="Масштаб интерфейса",
            subtitle="Размер поля, шрифта и клавиатуры",
        )
        scale_row.set_model(Gtk.StringList.new([f"{value}%" for value in SCALE_OPTIONS]))
        scale_row.set_selected(SCALE_OPTIONS.index(self.config.scale))
        scale_row.connect("notify::selected", self._on_scale_selected)
        appearance_group.add(scale_row)

        font_row = Adw.ActionRow(
            title="Гарнитура шрифта",
            subtitle="Выбор категории и системного шрифта",
        )
        font_controls = Gtk.Box(
            orientation=Gtk.Orientation.HORIZONTAL,
            spacing=8,
            valign=Gtk.Align.CENTER,
        )
        font_dropdown = Gtk.DropDown.new_from_strings([item[1] for item in FONT_CATEGORIES])
        font_dropdown.set_selected(FONT_KEYS.index(self.config.font))
        font_controls.append(font_dropdown)

        font_pickers: dict[str, Gtk.FontDialogButton] = {}
        for category, title, fallback_css in (
            ("sans", "Шрифт Sans", "Sans"),
            ("serif", "Шрифт Serif", "Serif"),
            ("mono", "Шрифт Monospace", "Monospace"),
        ):
            picker = self._build_font_picker(category, title, fallback_css)
            font_controls.append(picker)
            font_pickers[category] = picker

        font_dropdown.connect("notify::selected", self._on_font_category_selected, font_pickers)
        self._sync_font_pickers(font_pickers)
        font_row.add_suffix(font_controls)
        appearance_group.add(font_row)
        box.append(appearance_group)

        toolbar_view.set_content(box)
        dialog.set_content(toolbar_view)
        dialog.present()

    def _on_reset_stats_clicked(
        self, _button: Gtk.Button, dialog: Adw.Window, parent: Gtk.Window
    ) -> None:
        """Reset statistics and reopen the refreshed statistics dialog."""
        self.stats.reset()
        dialog.close()
        self._show_stats_dialog(parent)

    def _show_stats_dialog(self, parent: Gtk.Window) -> None:
        """Display the statistics window with a reset button and guess chart."""
        dialog = Adw.Window(transient_for=parent, modal=True, title="Статистика")
        dialog.set_default_size(350, 420)

        toolbar_view = Adw.ToolbarView()
        header = Adw.HeaderBar()
        reset_button = Gtk.Button(label="Сбросить")
        reset_button.add_css_class("destructive-action")
        reset_button.connect("clicked", self._on_reset_stats_clicked, dialog, parent)
        header.pack_start(reset_button)
        toolbar_view.add_top_bar(header)

        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        content.set_margin_top(16)
        content.set_margin_bottom(20)
        content.set_margin_start(20)
        content.set_margin_end(20)

        stats_data = self.stats.data
        played = stats_data["played"]
        wins = stats_data["wins"]
        win_pct = round((wins / played) * 100) if played else 0

        summary = Gtk.Box(
            orientation=Gtk.Orientation.HORIZONTAL,
            spacing=10,
            homogeneous=True,
        )
        metrics = (
            (str(played), "Игр"),
            (f"{win_pct}%", "Побед"),
            (str(stats_data["current_streak"]), "Текущая серия"),
            (str(stats_data["max_streak"]), "Макс. серия"),
        )
        for value, caption in metrics:
            column = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            value_label = Gtk.Label(label=value)
            value_label.add_css_class("stat-num")
            caption_label = Gtk.Label(
                label=caption,
                wrap=True,
                justify=Gtk.Justification.CENTER,
            )
            caption_label.add_css_class("stat-lbl")
            column.append(value_label)
            column.append(caption_label)
            summary.append(column)
        content.append(summary)

        distribution_title = Gtk.Label(label="Распределение попыток", xalign=0)
        distribution_title.add_css_class("heading")
        content.append(distribution_title)

        bars_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        max_guesses = max(stats_data["guesses"].values()) if stats_data["guesses"] else 0
        max_bar_width = 230
        for attempt in range(1, MAX_ATTEMPTS + 1):
            count = stats_data["guesses"].get(str(attempt), 0)
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
            number_label = Gtk.Label(label=str(attempt), width_chars=2)
            number_label.add_css_class("heading")
            bar_label = Gtk.Label(label=str(count), xalign=1)
            if count > 0 and max_guesses > 0:
                width = max(32, int((count / max_guesses) * max_bar_width))
                bar_label.set_size_request(width, -1)
                bar_label.add_css_class("bar-fill")
            else:
                bar_label.set_size_request(32, -1)
                bar_label.add_css_class("bar-empty")
            row.append(number_label)
            row.append(bar_label)
            bars_box.append(row)
        content.append(bars_box)

        word_count = self.dictionaries.word_count(
            self.config.dict_mode, self.config.strict_yo
        )
        mode_name = "Е ≠ Ё" if self.config.strict_yo else "Е = Ё"
        info_label = Gtk.Label(
            label=(
                f"{DICT_LABELS[self.config.dict_mode]} ({mode_name}) · "
                f"{word_count} слов"
            ),
            xalign=0,
            wrap=True,
        )
        info_label.add_css_class("stat-lbl")
        content.append(info_label)

        toolbar_view.set_content(content)
        dialog.set_content(toolbar_view)
        dialog.present()


def main() -> int:
    """Run the application entry point."""
    app = WordleApp()
    return app.run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
