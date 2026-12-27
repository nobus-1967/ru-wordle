"""Tests for the hidden answer reveal triggered by consecutive Escape presses."""

from __future__ import annotations

from types import ModuleType, SimpleNamespace


def _make_app_instance(app: ModuleType) -> object:
    """Create a minimal WordleApp-like object for secret-dialog logic tests."""
    instance = app.WordleApp.__new__(app.WordleApp)
    instance.game_over = False
    instance.target = "ПАРТА"
    instance.esc_streak = 0
    instance.props = SimpleNamespace(active_window=object())
    calls: list[object] = []
    instance._show_secret_answer_dialog = lambda parent: calls.append(parent)
    instance._secret_dialog_calls = calls
    return instance


def test_escape_streak_opens_dialog_on_fifth_press(app: ModuleType) -> None:
    """Five consecutive Escape presses open the secret answer dialog."""
    instance = _make_app_instance(app)

    for _ in range(4):
        assert instance._handle_escape_key() is False
    assert instance.esc_streak == 4
    assert instance._secret_dialog_calls == []

    assert instance._handle_escape_key() is True
    assert instance.esc_streak == 0
    assert len(instance._secret_dialog_calls) == 1


def test_escape_streak_resets_after_successful_trigger(app: ModuleType) -> None:
    """The counter restarts after the secret dialog is opened."""
    instance = _make_app_instance(app)

    for _ in range(5):
        instance._handle_escape_key()
    for _ in range(4):
        assert instance._handle_escape_key() is False

    assert instance.esc_streak == 4
    assert len(instance._secret_dialog_calls) == 1


def test_escape_streak_is_ignored_when_game_not_active(app: ModuleType) -> None:
    """Escape streak does nothing before a target exists or after game over."""
    instance = _make_app_instance(app)
    instance.target = ""
    for _ in range(5):
        assert instance._handle_escape_key() is False
    assert instance._secret_dialog_calls == []
    assert instance.esc_streak == 0

    instance = _make_app_instance(app)
    instance.game_over = True
    for _ in range(5):
        assert instance._handle_escape_key() is False
    assert instance._secret_dialog_calls == []
    assert instance.esc_streak == 0
