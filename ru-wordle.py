#!/usr/bin/env python3
"""Native GTK4 and Libadwaita desktop implementation of Russian Wordle."""

import json
import os
import random
import sys
import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("Pango", "1.0")

from gi.repository import Adw, Gdk, Gio, GLib, Gtk, Pango

APP_ID = "RuWordle"
APP_VERSION = "1.0.0"
ICON_NAME = "ru-wordle"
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


def build_dynamic_css(scale_percent, font_key, custom_family=""):
    """Generate CSS rules for UI scale (75..150) and selected font family."""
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
        escaped = custom_family.replace('"', '\"')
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
headerbar image {{
    -gtk-icon-size: {header_icon_size}px;
}}
toast label {{
    font-size: {toast_font}px;
}}
"""


def _is_serif_family(name_lower):
    """Identify serif font families by common naming patterns."""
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


def _font_matches_category(category, item):
    """Filter PangoFontFamily or PangoFontFace items by Sans, Serif, or Monospace."""
    if isinstance(item, Pango.FontFamily):
        family = item
    elif isinstance(item, Pango.FontFace):
        family = item.get_family()
    else:
        return True

    is_mono = family.is_monospace()
    if category == "mono":
        return is_mono
    if is_mono:
        return False

    is_serif = _is_serif_family(family.get_name().lower())
    if category == "serif":
        return is_serif
    if category == "sans":
        return not is_serif
    return True


def normalize_word(word, strict_yo=False):
    """Normalize a word to uppercase Cyrillic, preserving or folding 'Ё'."""
    cleaned = word.strip().upper()
    return cleaned if strict_yo else cleaned.replace("Ё", "Е")


class ConfigManager:
    """Persist user preferences for dictionary level, 'Ё' mode, theme, scale, and font."""

    def __init__(self, config_path):
        """Initialize configuration manager at config_path."""
        self.config_path = config_path
        self.data = self._load()

    @staticmethod
    def _defaults():
        """Return default configuration values."""
        return {
            "dict_mode": DEFAULT_DICT_MODE,
            "strict_yo": False,
            "theme": "system",
            "scale": DEFAULT_SCALE,
            "font": "system",
            "font_families": {key: "" for key in CUSTOM_FONT_KEYS},
        }

    def _load(self):
        """Load configuration from JSON file or fall back to defaults."""
        cfg = self._defaults()
        if not os.path.exists(self.config_path):
            return cfg
        try:
            with open(self.config_path, encoding="utf-8") as fh:
                raw = json.load(fh)
            if isinstance(raw, dict):
                dict_mode = raw.get("dict_mode", DEFAULT_DICT_MODE)
                if dict_mode in DICT_KEYS:
                    cfg["dict_mode"] = dict_mode
                cfg["strict_yo"] = bool(raw.get("strict_yo", False))
                theme = raw.get("theme", "system")
                if theme in THEME_MODES:
                    cfg["theme"] = theme
                scale = int(raw.get("scale", DEFAULT_SCALE))
                if scale in SCALE_OPTIONS:
                    cfg["scale"] = scale
                font_key = raw.get("font", "system")
                if font_key in FONT_KEYS:
                    cfg["font"] = font_key
                families = raw.get("font_families", {})
                if isinstance(families, dict):
                    for key in CUSTOM_FONT_KEYS:
                        val = families.get(key, "")
                        if isinstance(val, str):
                            cfg["font_families"][key] = val.strip()
        except Exception:
            pass
        return cfg

    def _save(self):
        """Write current configuration to disk."""
        try:
            os.makedirs(os.path.dirname(os.path.abspath(self.config_path)), exist_ok=True)
            with open(self.config_path, "w", encoding="utf-8") as fh:
                json.dump(self.data, fh, ensure_ascii=False, indent=2)
        except Exception:
            pass

    @property
    def dict_mode(self):
        """Return the selected dictionary mode ('start' or 'full')."""
        return self.data["dict_mode"]

    @dict_mode.setter
    def dict_mode(self, value):
        """Update and persist the selected dictionary mode."""
        if value in DICT_KEYS:
            self.data["dict_mode"] = value
            self._save()

    @property
    def strict_yo(self):
        """Return True when 'Е' and 'Ё' are treated as distinct letters."""
        return self.data["strict_yo"]

    @strict_yo.setter
    def strict_yo(self, value):
        """Update and persist the strict 'Ё' mode flag."""
        self.data["strict_yo"] = bool(value)
        self._save()

    @property
    def theme(self):
        """Return the active theme preference ('system', 'light', or 'dark')."""
        return self.data["theme"]

    @theme.setter
    def theme(self, value):
        """Update and persist the active theme preference."""
        if value in THEME_MODES:
            self.data["theme"] = value
            self._save()

    @property
    def scale(self):
        """Return the configured UI scale percentage (75, 100, 125, or 150)."""
        return self.data["scale"]

    @scale.setter
    def scale(self, value):
        """Update and persist the UI scale percentage."""
        int_val = int(value)
        if int_val in SCALE_OPTIONS:
            self.data["scale"] = int_val
            self._save()

    @property
    def font(self):
        """Return the selected font category key ('system', 'sans', 'serif', or 'mono')."""
        return self.data["font"]

    @font.setter
    def font(self, value):
        """Update and persist the selected font category key."""
        if value in FONT_KEYS:
            self.data["font"] = value
            self._save()

    def get_font_family(self, category):
        """Return the saved system font family name for a category, or empty string."""
        return self.data["font_families"].get(category, "")

    def set_font_family(self, category, family_name):
        """Persist a custom system font family name for 'sans', 'serif', or 'mono'."""
        if category in CUSTOM_FONT_KEYS:
            self.data["font_families"][category] = family_name.strip()
            self._save()


class DictionaryManager:
    """Manage training and full 5-letter word lists with merged/strict 'Ё' sets."""

    def __init__(self, search_dirs):
        """Load dictionary files from search directories and build word sets."""
        self.buckets = self._load_all(search_dirs)

    @staticmethod
    def _read_base_words(path):
        """Read and deduplicate 5-letter words with preserved 'Ё' from a UTF-8 file."""
        if not os.path.exists(path):
            return []
        with open(path, encoding="utf-8") as fh:
            words = {
                normalize_word(line, strict_yo=True)
                for line in fh
                if len(line.strip()) == WORD_LENGTH
            }
        return sorted(words)

    @staticmethod
    def _build_bucket(strict_words):
        """Build strict and merged lists and lookup sets from a base word list."""
        merged_words = sorted({normalize_word(w, strict_yo=False) for w in strict_words})
        return {
            "strict_words": strict_words,
            "merged_words": merged_words,
            "strict_set": set(strict_words),
            "merged_set": set(merged_words),
        }

    def _find_file(self, search_dirs, filename):
        """Locate the first existing path for filename across search_dirs."""
        for directory in search_dirs:
            candidate = os.path.join(directory, filename)
            if os.path.exists(candidate):
                return candidate
        return None

    def _load_all(self, search_dirs):
        """Load training and full dictionaries with legacy and built-in fallbacks."""
        fallback_words = sorted({w for w in FALLBACK_STRICT if len(w) == WORD_LENGTH})
        legacy_path = self._find_file(search_dirs, LEGACY_DICT_FILENAME)
        legacy_words = self._read_base_words(legacy_path) if legacy_path else []

        loaded_raw = {}
        for mode_key, _label, filename in DICT_MODES:
            path = self._find_file(search_dirs, filename)
            loaded_raw[mode_key] = self._read_base_words(path) if path else []

        default_base = (
            loaded_raw.get("start")
            or loaded_raw.get("full")
            or legacy_words
            or fallback_words
        )

        buckets = {}
        for mode_key in DICT_KEYS:
            words = loaded_raw[mode_key] or default_base
            buckets[mode_key] = self._build_bucket(words)
        return buckets

    def word_count(self, dict_mode, strict_yo):
        """Return the number of words for the specified dictionary mode and 'Ё' setting."""
        bucket = self.buckets.get(dict_mode) or self.buckets[DEFAULT_DICT_MODE]
        key = "strict_words" if strict_yo else "merged_words"
        return len(bucket[key])

    def active_words(self, dict_mode, strict_yo):
        """Return the active sorted word list for the selected dictionary and 'Ё' mode."""
        bucket = self.buckets.get(dict_mode) or self.buckets[DEFAULT_DICT_MODE]
        return bucket["strict_words"] if strict_yo else bucket["merged_words"]

    def pick_target(self, dict_mode, strict_yo):
        """Select a random secret word for the selected dictionary and 'Ё' mode."""
        return random.choice(self.active_words(dict_mode, strict_yo))

    def is_valid_guess(self, word, dict_mode, strict_yo):
        """Validate whether a guessed word exists in the active dictionary."""
        bucket = self.buckets.get(dict_mode) or self.buckets[DEFAULT_DICT_MODE]
        word_set = bucket["strict_set"] if strict_yo else bucket["merged_set"]
        return word in word_set


class StatsManager:
    """Track, persist, and reset player game statistics."""

    def __init__(self, stats_path):
        """Initialize statistics manager at stats_path."""
        self.stats_path = stats_path
        self.data = self._load()

    @staticmethod
    def _defaults():
        """Return an empty statistics structure."""
        return {
            "played": 0,
            "wins": 0,
            "current_streak": 0,
            "max_streak": 0,
            "guesses": {str(i): 0 for i in range(1, MAX_ATTEMPTS + 1)},
        }

    def _load(self):
        """Load statistics from disk or return defaults."""
        stats = self._defaults()
        if not os.path.exists(self.stats_path):
            return stats
        try:
            with open(self.stats_path, encoding="utf-8") as fh:
                raw = json.load(fh)
            if isinstance(raw, dict):
                stats["played"] = int(raw.get("played", 0))
                stats["wins"] = int(raw.get("wins", 0))
                stats["current_streak"] = int(raw.get("current_streak", 0))
                stats["max_streak"] = int(raw.get("max_streak", 0))
                guesses = raw.get("guesses", {})
                if isinstance(guesses, dict):
                    for key in stats["guesses"]:
                        stats["guesses"][key] = int(guesses.get(key, 0))
        except Exception:
            pass
        return stats

    def _save(self):
        """Persist current statistics to disk."""
        try:
            os.makedirs(os.path.dirname(os.path.abspath(self.stats_path)), exist_ok=True)
            with open(self.stats_path, "w", encoding="utf-8") as fh:
                json.dump(self.data, fh, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def record_game(self, won, attempts=0):
        """Record the outcome of a finished round and save to disk."""
        self.data["played"] += 1
        if won:
            self.data["wins"] += 1
            self.data["current_streak"] += 1
            if self.data["current_streak"] > self.data["max_streak"]:
                self.data["max_streak"] = self.data["current_streak"]
            attempt_key = str(attempts)
            if attempt_key in self.data["guesses"]:
                self.data["guesses"][attempt_key] += 1
        else:
            self.data["current_streak"] = 0
        self._save()

    def reset(self):
        """Reset all statistics counters to zero and save to disk."""
        self.data = self._defaults()
        self._save()


class WordleApp(Adw.Application):
    """Main GTK4 and Libadwaita application controller for Russian Wordle."""

    def __init__(self):
        """Initialize application services, directories, and board state."""
        super().__init__(application_id=APP_ID)
        script_dir = os.path.dirname(os.path.realpath(__file__))
        user_data_dir = os.path.join(GLib.get_user_data_dir(), "ru-wordle")

        self.config = ConfigManager(os.path.join(user_data_dir, "config.json"))
        self.stats = StatsManager(os.path.join(user_data_dir, "stats.json"))
        self.dictionaries = DictionaryManager((script_dir, user_data_dir, "/usr/share/ru-wordle"))

        self.target = ""
        self.row = 0
        self.col = 0
        self.grid_data = [[""] * WORD_LENGTH for _ in range(MAX_ATTEMPTS)]
        self.game_over = False

        self.tiles = []
        self.key_buttons = {}
        self.board_grid = None
        self.main_box = None
        self.keyboard_container = None
        self.kb_box = None
        self.kb_rows_boxes = []
        self.toast_overlay = None
        self.dynamic_css_provider = None

        self.add_main_option(
            "version",
            ord("v"),
            GLib.OptionFlags.NONE,
            GLib.OptionArg.NONE,
            "Show application version and exit",
            None,
        )

    def do_handle_local_options(self, options):
        """Handle --version CLI flag before application activation."""
        if options.contains("version"):
            print(f"Wordle (RU) {APP_VERSION}")
            return 0
        return -1

    def do_startup(self):
        """Register application-level GActions."""
        Adw.Application.do_startup(self)
        about_action = Gio.SimpleAction.new("about", None)
        about_action.connect("activate", self._on_about_action)
        self.add_action(about_action)

    def do_activate(self):
        """Apply theme and styles, build main window if needed, and present it."""
        self._apply_theme()
        self._load_css()
        win = self.props.active_window
        if not win:
            win = self._build_main_window()
        self._apply_appearance(resize_window=True)
        self.reset_game()
        win.present()

    def _apply_theme(self):
        """Apply the configured AdwStyleManager color scheme."""
        style_manager = Adw.StyleManager.get_default()
        mapping = {
            "system": Adw.ColorScheme.DEFAULT,
            "light": Adw.ColorScheme.FORCE_LIGHT,
            "dark": Adw.ColorScheme.FORCE_DARK,
        }
        style_manager.set_color_scheme(mapping.get(self.config.theme, Adw.ColorScheme.DEFAULT))

    def _load_css(self):
        """Register static and dynamic appearance CSS providers."""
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

    def _build_main_window(self):
        """Construct the primary application window and its child widgets."""
        win = Adw.ApplicationWindow(application=self)
        win.set_title("Wordle (RU)")
        win.set_icon_name(ICON_NAME)

        factor = self.config.scale / 100.0
        win.set_default_size(round(470 * factor), round(660 * factor))

        self.toast_overlay = Adw.ToastOverlay()
        toolbar_view = Adw.ToolbarView()
        toolbar_view.add_top_bar(self._build_header_bar(win))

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

        key_ctrl = Gtk.EventControllerKey()
        key_ctrl.connect("key-pressed", self._on_hardware_key)
        win.add_controller(key_ctrl)

        toolbar_view.set_content(self.main_box)
        self.toast_overlay.set_child(toolbar_view)
        win.set_content(self.toast_overlay)
        return win

    def _build_header_bar(self, win):
        """Create the top header bar with game actions and application menu."""
        header = Adw.HeaderBar()

        new_btn = Gtk.Button(label="Новая игра")
        new_btn.connect("clicked", lambda _: self.reset_game())
        header.pack_start(new_btn)

        menu = Gio.Menu()
        menu.append("О приложении", "app.about")
        menu_btn = Gtk.MenuButton(
            icon_name="open-menu-symbolic",
            menu_model=menu,
            tooltip_text="Меню",
        )
        header.pack_end(menu_btn)

        stats_btn = Gtk.Button(
            icon_name="view-list-bullet-symbolic",
            tooltip_text="Статистика",
        )
        stats_btn.connect("clicked", lambda _: self._show_stats_dialog(win))
        header.pack_end(stats_btn)

        settings_btn = Gtk.Button(
            icon_name="emblem-system-symbolic",
            tooltip_text="Настройки",
        )
        settings_btn.connect("clicked", lambda _: self._show_settings_dialog(win))
        header.pack_end(settings_btn)

        return header

    def _on_about_action(self, _action, _param):
        """Present the Adwaita About window showing version 1.0.0."""
        about = Adw.AboutWindow(
            transient_for=self.props.active_window,
            application_name="Wordle (RU)",
            application_icon=ICON_NAME,
            version=APP_VERSION,
            developer_name="nobus-1967",
            license_type=Gtk.License.MIT_X11,
            website="https://github.com/nobus-1967",
            comments="Игра Wordle на русском языке (GTK4 / Libadwaita).",
        )
        about.present()

    def _apply_appearance(self, resize_window=False):
        """Apply configured UI scale, font family, and layout spacing."""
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

        win = self.props.active_window
        if resize_window and win and not win.is_maximized():
            win.set_default_size(round(470 * factor), round(660 * factor))

    def _build_board_grid(self):
        """Create the 6x5 grid of letter tile labels."""
        grid = Gtk.Grid(row_spacing=6, column_spacing=6, halign=Gtk.Align.CENTER)
        self.tiles = []
        for r in range(MAX_ATTEMPTS):
            row_tiles = []
            for c in range(WORD_LENGTH):
                lbl = Gtk.Label(label="")
                lbl.add_css_class("tile")
                grid.attach(lbl, c, r, 1, 1)
                row_tiles.append(lbl)
            self.tiles.append(row_tiles)
        return grid

    def _rebuild_keyboard(self):
        """Render the on-screen keyboard layout matching the current 'Ё' mode and scale."""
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

        for kb_row in layout:
            row_box = Gtk.Box(
                orientation=Gtk.Orientation.HORIZONTAL,
                spacing=row_gap,
                halign=Gtk.Align.CENTER,
            )
            for key in kb_row:
                btn = Gtk.Button(label=key)
                btn.add_css_class("key-btn")
                btn.set_can_focus(False)
                btn.connect("clicked", lambda _b, k=key: self._handle_input(k))
                row_box.append(btn)
                if len(key) == 1 and key != "⌫":
                    self.key_buttons[key] = btn
            self.kb_box.append(row_box)
            self.kb_rows_boxes.append(row_box)

        self.keyboard_container.append(self.kb_box)

    def _notify(self, text):
        """Show a transient toast message."""
        if self.toast_overlay:
            self.toast_overlay.add_toast(Adw.Toast.new(text))

    def reset_game(self):
        """Reset the board, keyboard highlights, and pick a new secret word."""
        dict_mode = self.config.dict_mode
        strict_yo = self.config.strict_yo
        self.target = self.dictionaries.pick_target(dict_mode, strict_yo)
        self.row = 0
        self.col = 0
        self.game_over = False
        self.grid_data = [[""] * WORD_LENGTH for _ in range(MAX_ATTEMPTS)]

        tile_classes = ("tile-filled", "tile-correct", "tile-present", "tile-absent")
        for r in range(MAX_ATTEMPTS):
            for c in range(WORD_LENGTH):
                tile = self.tiles[r][c]
                tile.set_label("")
                for cls in tile_classes:
                    tile.remove_css_class(cls)

        key_classes = ("tile-correct", "tile-present", "tile-absent")
        for btn in self.key_buttons.values():
            for cls in key_classes:
                btn.remove_css_class(cls)

    def _on_hardware_key(self, _ctrl, keyval, _keycode, _state):
        """Handle hardware keyboard input events."""
        if keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter):
            self._handle_input("ВВОД")
            return True
        if keyval == Gdk.KEY_BackSpace:
            self._handle_input("⌫")
            return True
        codepoint = Gdk.keyval_to_unicode(keyval)
        if codepoint:
            char = normalize_word(chr(codepoint), strict_yo=self.config.strict_yo)
            if char in self.key_buttons:
                self._handle_input(char)
                return True
        return False

    def _handle_input(self, key):
        """Process character input, backspace deletion, or guess submission."""
        if self.game_over:
            return
        if key == "⌫":
            if self.col > 0:
                self.col -= 1
                self.grid_data[self.row][self.col] = ""
                tile = self.tiles[self.row][self.col]
                tile.set_label("")
                tile.remove_css_class("tile-filled")
        elif key == "ВВОД":
            self._submit_row()
        elif len(key) == 1 and self.col < WORD_LENGTH:
            self.grid_data[self.row][self.col] = key
            tile = self.tiles[self.row][self.col]
            tile.set_label(key)
            tile.add_css_class("tile-filled")
            self.col += 1

    @staticmethod
    def _evaluate_guess(guess, target):
        """Calculate per-letter Wordle match classes for a guess against target."""
        statuses = ["tile-absent"] * WORD_LENGTH
        remaining = list(target)

        for idx in range(WORD_LENGTH):
            if guess[idx] == remaining[idx]:
                statuses[idx] = "tile-correct"
                remaining[idx] = None

        for idx in range(WORD_LENGTH):
            if statuses[idx] == "tile-absent" and guess[idx] in remaining:
                statuses[idx] = "tile-present"
                remaining[remaining.index(guess[idx])] = None

        return statuses

    def _update_key_style(self, letter, status):
        """Update an on-screen keyboard button color without downgrading priority."""
        btn = self.key_buttons.get(letter)
        if not btn:
            return
        if status == "tile-correct":
            btn.remove_css_class("tile-present")
            btn.remove_css_class("tile-absent")
            btn.add_css_class("tile-correct")
        elif status == "tile-present" and not btn.has_css_class("tile-correct"):
            btn.remove_css_class("tile-absent")
            btn.add_css_class("tile-present")
        elif status == "tile-absent" and not (
            btn.has_css_class("tile-correct") or btn.has_css_class("tile-present")
        ):
            btn.add_css_class("tile-absent")

    def _submit_row(self):
        """Validate the active row, update tiles and keyboard, and check game end."""
        if self.col < WORD_LENGTH:
            self._notify("Введите слово из 5 букв")
            return

        dict_mode = self.config.dict_mode
        strict_yo = self.config.strict_yo
        guess = "".join(self.grid_data[self.row])
        if not self.dictionaries.is_valid_guess(guess, dict_mode=dict_mode, strict_yo=strict_yo):
            self._notify("Слова нет в словаре")
            return

        statuses = self._evaluate_guess(guess, self.target)
        for idx, status in enumerate(statuses):
            tile = self.tiles[self.row][idx]
            tile.remove_css_class("tile-filled")
            tile.add_css_class(status)
            self._update_key_style(guess[idx], status)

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

    def _open_stats_delayed(self):
        """Open the statistics dialog after a short end-of-round delay."""
        win = self.props.active_window
        if win:
            self._show_stats_dialog(win)
        return False

    def _show_settings_dialog(self, parent):
        """Display the settings window for dictionary mode, 'Ё' option, theme, scale, and font."""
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

        def build_dict_model():
            strict = self.config.strict_yo
            items = [
                f"{label} ({self.dictionaries.word_count(key, strict)} слов)"
                for key, label, _fn in DICT_MODES
            ]
            return Gtk.StringList.new(items)

        dict_row.set_model(build_dict_model())
        dict_row.set_selected(DICT_KEYS.index(self.config.dict_mode))

        mode_row = Adw.SwitchRow(title="Строгий режим (Е ≠ Ё)")
        mode_row.set_active(self.config.strict_yo)

        def sync_mode_subtitle():
            count = self.dictionaries.word_count(self.config.dict_mode, self.config.strict_yo)
            mode_row.set_subtitle(
                f"Выкл.: Е и Ё взаимозаменяемы. Вкл.: добавляется клавиша Ё ({count} слов)."
            )

        sync_mode_subtitle()

        def on_dict_selected(row, _param):
            idx = row.get_selected()
            if 0 <= idx < len(DICT_KEYS):
                selected_mode = DICT_KEYS[idx]
                if selected_mode != self.config.dict_mode:
                    self.config.dict_mode = selected_mode
                    sync_mode_subtitle()
                    self.reset_game()
                    self._notify(f"Выбран: {DICT_LABELS[selected_mode]}. Начата новая игра")

        def on_mode_toggled(row, _param):
            enabled = row.get_active()
            if enabled != self.config.strict_yo:
                self.config.strict_yo = enabled
                current_idx = DICT_KEYS.index(self.config.dict_mode)
                dict_row.set_model(build_dict_model())
                dict_row.set_selected(current_idx)
                sync_mode_subtitle()
                self._rebuild_keyboard()
                self.reset_game()
                label = "Строгий (Е ≠ Ё)" if enabled else "Стандартный (Е = Ё)"
                self._notify(f"Режим: {label}. Начата новая игра")

        dict_row.connect("notify::selected", on_dict_selected)
        mode_row.connect("notify::active", on_mode_toggled)
        mode_group.add(dict_row)
        mode_group.add(mode_row)
        box.append(mode_group)

        appearance_group = Adw.PreferencesGroup(title="Оформление и шрифт")

        theme_row = Adw.ComboRow(title="Тема интерфейса")
        theme_labels = Gtk.StringList.new(["Системная", "Светлая", "Тёмная"])
        theme_row.set_model(theme_labels)
        theme_row.set_selected(THEME_MODES.index(self.config.theme))

        def on_theme_selected(row, _param):
            idx = row.get_selected()
            if 0 <= idx < len(THEME_MODES):
                selected_theme = THEME_MODES[idx]
                if selected_theme != self.config.theme:
                    self.config.theme = selected_theme
                    self._apply_theme()

        theme_row.connect("notify::selected", on_theme_selected)
        appearance_group.add(theme_row)

        scale_row = Adw.ComboRow(
            title="Масштаб интерфейса",
            subtitle="Размер поля, шрифта и клавиатуры",
        )
        scale_labels = Gtk.StringList.new([f"{val}%" for val in SCALE_OPTIONS])
        scale_row.set_model(scale_labels)
        scale_row.set_selected(SCALE_OPTIONS.index(self.config.scale))

        def on_scale_selected(row, _param):
            idx = row.get_selected()
            if 0 <= idx < len(SCALE_OPTIONS):
                selected_scale = SCALE_OPTIONS[idx]
                if selected_scale != self.config.scale:
                    self.config.scale = selected_scale
                    self._apply_appearance(resize_window=True)

        scale_row.connect("notify::selected", on_scale_selected)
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

        font_pickers = {}
        for category, cat_title, fallback_css in (
            ("sans", "Шрифт Sans", "Sans"),
            ("serif", "Шрифт Serif", "Serif"),
            ("mono", "Шрифт Monospace", "Monospace"),
        ):
            font_dialog = Gtk.FontDialog(title=cat_title)
            custom_filter = Gtk.CustomFilter.new(
                lambda item, cat=category: _font_matches_category(cat, item)
            )
            font_dialog.set_filter(custom_filter)

            picker_btn = Gtk.FontDialogButton(dialog=font_dialog)
            picker_btn.set_level(Gtk.FontLevel.FAMILY)
            picker_btn.set_use_font(True)
            picker_btn.set_use_size(False)
            picker_btn.set_tooltip_text(f"Выбрать системный шрифт ({cat_title})")

            saved_family = self.config.get_font_family(category)
            desc = Pango.FontDescription.from_string(saved_family or fallback_css)
            picker_btn.set_font_desc(desc)

            def on_font_desc_changed(btn, _param, cat=category):
                font_desc = btn.get_font_desc()
                if font_desc:
                    family = font_desc.get_family() or ""
                    self.config.set_font_family(cat, family)
                    if self.config.font == cat:
                        self._apply_appearance(resize_window=False)

            picker_btn.connect("notify::font-desc", on_font_desc_changed)
            font_controls.append(picker_btn)
            font_pickers[category] = picker_btn

        def sync_font_pickers():
            active_cat = self.config.font
            for cat, btn in font_pickers.items():
                btn.set_visible(cat == active_cat)

        def on_font_category_selected(dropdown, _param):
            idx = dropdown.get_selected()
            if 0 <= idx < len(FONT_KEYS):
                selected_font = FONT_KEYS[idx]
                if selected_font != self.config.font:
                    self.config.font = selected_font
                    self._apply_appearance(resize_window=False)
                sync_font_pickers()

        font_dropdown.connect("notify::selected", on_font_category_selected)
        sync_font_pickers()

        font_row.add_suffix(font_controls)
        appearance_group.add(font_row)

        box.append(appearance_group)

        toolbar_view.set_content(box)
        dialog.set_content(toolbar_view)
        dialog.present()

    def _show_stats_dialog(self, parent):
        """Display the player statistics modal window with reset support."""
        dialog = Adw.Window(transient_for=parent, modal=True, title="Статистика")
        dialog.set_default_size(350, 420)

        toolbar_view = Adw.ToolbarView()
        header = Adw.HeaderBar()

        reset_btn = Gtk.Button(label="Сбросить")
        reset_btn.add_css_class("destructive-action")

        def on_reset(_btn):
            self.stats.reset()
            dialog.close()
            self._show_stats_dialog(parent)

        reset_btn.connect("clicked", on_reset)
        header.pack_start(reset_btn)
        toolbar_view.add_top_bar(header)

        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        content.set_margin_top(16)
        content.set_margin_bottom(20)
        content.set_margin_start(20)
        content.set_margin_end(20)

        sdata = self.stats.data
        played = sdata["played"]
        wins = sdata["wins"]
        win_pct = round((wins / played) * 100) if played > 0 else 0

        summary = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10, homogeneous=True)
        metrics = (
            (str(played), "Игр"),
            (f"{win_pct}%", "Побед"),
            (str(sdata["current_streak"]), "Текущая серия"),
            (str(sdata["max_streak"]), "Макс. серия"),
        )
        for value, caption in metrics:
            col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            val_lbl = Gtk.Label(label=value)
            val_lbl.add_css_class("stat-num")
            cap_lbl = Gtk.Label(label=caption, wrap=True, justify=Gtk.Justification.CENTER)
            cap_lbl.add_css_class("stat-lbl")
            col.append(val_lbl)
            col.append(cap_lbl)
            summary.append(col)
        content.append(summary)

        dist_title = Gtk.Label(label="Распределение попыток", xalign=0)
        dist_title.add_css_class("heading")
        content.append(dist_title)

        bars_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        max_guesses = max(sdata["guesses"].values()) if sdata["guesses"] else 0
        max_bar_width = 230

        for attempt in range(1, MAX_ATTEMPTS + 1):
            count = sdata["guesses"].get(str(attempt), 0)
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
            num_lbl = Gtk.Label(label=str(attempt), width_chars=2)
            num_lbl.add_css_class("heading")

            bar_lbl = Gtk.Label(label=str(count), xalign=1)
            if count > 0 and max_guesses > 0:
                width = max(32, int((count / max_guesses) * max_bar_width))
                bar_lbl.set_size_request(width, -1)
                bar_lbl.add_css_class("bar-fill")
            else:
                bar_lbl.set_size_request(32, -1)
                bar_lbl.add_css_class("bar-empty")

            row.append(num_lbl)
            row.append(bar_lbl)
            bars_box.append(row)
        content.append(bars_box)

        dict_mode = self.config.dict_mode
        strict_yo = self.config.strict_yo
        active_count = self.dictionaries.word_count(dict_mode, strict_yo)
        dict_name = DICT_LABELS[dict_mode]
        mode_name = "Е ≠ Ё" if strict_yo else "Е = Ё"
        info_lbl = Gtk.Label(
            label=f"{dict_name} ({mode_name}) · {active_count} слов",
            xalign=0,
            wrap=True,
        )
        info_lbl.add_css_class("stat-lbl")
        content.append(info_lbl)

        toolbar_view.set_content(content)
        dialog.set_content(toolbar_view)
        dialog.present()


def main():
    """Application entry point."""
    app = WordleApp()
    return app.run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
