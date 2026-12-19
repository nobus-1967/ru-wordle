"""Tests for one-shot hints, locked letters, and keyboard metadata."""

from __future__ import annotations

from types import ModuleType, SimpleNamespace


class FakeTile:
    """Minimal stand-in for a Gtk.Label used by board state tests."""

    def __init__(self) -> None:
        """Create an empty tile with no CSS classes."""
        self.label = ""
        self.classes: set[str] = set()

    def set_label(self, value: str) -> None:
        """Store the displayed letter."""
        self.label = value

    def add_css_class(self, css_class: str) -> None:
        """Record an applied CSS class."""
        self.classes.add(css_class)

    def remove_css_class(self, css_class: str) -> None:
        """Remove a previously applied CSS class."""
        self.classes.discard(css_class)


class FakeDictionaries:
    """Dictionary stub with a fixed secret word."""

    def __init__(self, target: str) -> None:
        """Store the word that should be picked for each game."""
        self.target = target

    def pick_target(self, _dict_mode: str, _strict_yo: bool) -> str:
        """Return the fixed secret word."""
        return self.target

    def is_valid_guess(
        self, _guess: str, dict_mode: str, strict_yo: bool
    ) -> bool:
        """Accept every guess so board transitions can be tested."""
        return True


def build_test_app(app: ModuleType, target: str = "СЛОВО") -> ModuleType:
    """Create an application instance with isolated tiles, config, and dictionaries."""
    instance = app.WordleApp()
    real_config = instance.config
    instance.config = SimpleNamespace(
        dict_mode=real_config.dict_mode,
        strict_yo=real_config.strict_yo,
        hints_enabled=True,
        scale=real_config.scale,
        font=real_config.font,
        theme=real_config.theme,
        get_font_family=real_config.get_font_family,
    )
    instance.tiles = [
        [FakeTile() for _ in range(app.WORD_LENGTH)]
        for _ in range(app.MAX_ATTEMPTS)
    ]
    instance.dictionaries = FakeDictionaries(target)
    instance.toast_overlay = None
    instance.reset_game()
    return instance


def test_hint_reveals_first_position_once(app: ModuleType) -> None:
    """The first hint shows a grey letter but does not lock the cell."""
    game = build_test_app(app)
    assert game.col == 0

    game._use_hint()

    assert game.hint_used is True
    assert game.hint_positions == {0}
    assert game.grid_data[0][0] == ""
    assert game.tiles[0][0].label == "С"
    assert game.col == 0
    assert "tile-hint" in game.tiles[0][0].classes

    game._use_hint()
    assert game.hint_positions == {0}


def test_hint_skips_already_solved_positions(app: ModuleType) -> None:
    """A solved first letter is skipped and the next unknown letter is revealed."""
    game = build_test_app(app)

    game.correct_positions.add(0)
    game._prepare_current_row()
    assert game.col == 0
    assert game.grid_data[0][0] == ""
    assert game.tiles[0][0].label == "С"
    assert "tile-hint" in game.tiles[0][0].classes

    game._use_hint()

    assert game.hint_positions == {1}
    assert game.grid_data[0][1] == ""
    assert game.tiles[0][1].label == "Л"
    assert "tile-hint" in game.tiles[0][1].classes


def test_next_hint_index_and_unlocked_index_helpers(app: ModuleType) -> None:
    """Pure helpers find the first unknown and first editable positions."""
    assert app.next_hint_index(frozenset()) == 0
    assert app.next_hint_index(frozenset({0, 1, 3, 4})) == 2
    assert app.next_hint_index(frozenset(range(app.WORD_LENGTH))) is None

    assert app.next_unlocked_index(0, frozenset({0, 1})) == 2
    assert app.next_unlocked_index(2, frozenset({0, 1})) == 2
    assert app.next_unlocked_index(0, frozenset(range(app.WORD_LENGTH))) == app.WORD_LENGTH


def test_typing_and_backspace_restore_hint_display(app: ModuleType) -> None:
    """Typing over a hinted slot is allowed and backspace restores the hint."""
    game = build_test_app(app)
    game.correct_positions.add(0)
    game._prepare_current_row()

    game._append_letter("Х")
    assert game.grid_data[0][0] == "Х"
    assert game.tiles[0][0].label == "Х"
    assert "tile-filled" in game.tiles[0][0].classes

    game._delete_last_letter()
    assert game.grid_data[0][0] == ""
    assert game.tiles[0][0].label == "С"
    assert "tile-hint" in game.tiles[0][0].classes
    assert game.col == 0


def test_hint_can_be_disabled_in_settings(app: ModuleType) -> None:
    """A disabled hint leaves the board unchanged."""
    game = build_test_app(app)
    game.config.hints_enabled = False

    game._use_hint()

    assert game.hint_used is False
    assert game.hint_positions == set()
    assert game.grid_data[0] == [""] * app.WORD_LENGTH


def test_hint_letter_can_be_overwritten_but_hint_returns_on_delete(app: ModuleType) -> None:
    """Hinted letters are editable; deleting restores the grey hint display."""
    game = build_test_app(app)

    game._use_hint()
    for letter in "СЛОВА":
        game._append_letter(letter)
    game._submit_row()

    assert game.row == 1
    assert game.hint_positions == {0}
    assert game.correct_positions == {0, 1, 2, 3}
    assert game.grid_data[1][0] == ""
    assert game.tiles[1][0].label == "С"
    assert "tile-hint" in game.tiles[1][0].classes

    game._append_letter("Я")
    assert game.grid_data[1][0] == "Я"
    assert "tile-filled" in game.tiles[1][0].classes

    game._delete_last_letter()
    assert game.grid_data[1][0] == ""
    assert game.tiles[1][0].label == "С"
    assert "tile-hint" in game.tiles[1][0].classes


def test_keyboard_metadata_and_rules(app: ModuleType) -> None:
    """Keyboard constants and the rules text describe the redesigned controls."""
    assert app.HINT_KEY == "*"
    assert app.BACKSPACE_KEY == "⌫"
    assert app.SUBMIT_LABEL == "ПРОВЕРКА"

    for strict_yo in (False, True):
        layout = app.KEYBOARD_LAYOUTS[strict_yo]
        assert layout[2][0] == app.HINT_KEY
        assert layout[2][-1] == app.BACKSPACE_KEY
        assert all(key.isalpha() for key in layout[0] + layout[1])

    assert "ПРАВИЛА ИГРЫ" in app.RULES_TEXT
    assert "*" in app.RULES_TEXT
    assert "ПРОВЕРКА" in app.RULES_TEXT
    assert app.RULES_ACTION == "rules"


def test_css_defines_hint_and_submit_classes(app: ModuleType) -> None:
    """Generated and static CSS include styles for the new keyboard buttons."""
    dynamic = app.build_dynamic_css(125, "system")
    assert ".hint-btn" in dynamic
    assert ".submit-btn" in dynamic
    assert ".tile-hint" in app.STATIC_CSS
