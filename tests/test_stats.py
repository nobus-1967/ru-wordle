"""Tests for statistics recording, persistence, and reset."""

from __future__ import annotations

import json
from pathlib import Path
from types import ModuleType


def test_defaults_contain_all_modes_and_attempt_buckets(
    app: ModuleType, tmp_path: Path
) -> None:
    """A fresh statistics file has zeroed counters for each dictionary mode."""
    manager = app.StatsManager(str(tmp_path / "stats.json"))

    assert tuple(manager.data.keys()) == app.DICT_KEYS
    for mode_key in app.DICT_KEYS:
        stats = manager.mode_stats(mode_key)
        assert stats["played"] == 0
        assert stats["wins"] == 0
        assert stats["current_streak"] == 0
        assert stats["max_streak"] == 0
        assert stats["hint_games"] == 0
        assert stats["hint_wins"] == 0
        assert stats["guesses"] == {str(i): 0 for i in range(1, app.MAX_ATTEMPTS + 1)}


def test_record_game_updates_streaks_attempts_and_hints(
    app: ModuleType, tmp_path: Path
) -> None:
    """Wins/losses are tracked per mode, including hint usage counts."""
    path = tmp_path / "stats.json"
    manager = app.StatsManager(str(path))

    manager.record_game("start", won=True, attempts=3, hint_used=True)
    manager.record_game("start", won=True, attempts=1, hint_used=False)
    manager.record_game("start", won=False, hint_used=True)
    manager.record_game("middle", won=True, attempts=2, hint_used=False)

    start = manager.mode_stats("start")
    middle = manager.mode_stats("middle")

    assert start["played"] == 3
    assert start["wins"] == 2
    assert start["current_streak"] == 0
    assert start["max_streak"] == 2
    assert start["hint_games"] == 2
    assert start["hint_wins"] == 1
    assert start["guesses"]["1"] == 1
    assert start["guesses"]["2"] == 0
    assert start["guesses"]["3"] == 1
    assert middle["played"] == 1
    assert middle["wins"] == 1
    assert middle["hint_games"] == 0
    assert middle["guesses"]["2"] == 1

    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["version"] == 2
    assert saved["modes"]["start"]["max_streak"] == 2


def test_reset_clears_selected_mode_only(app: ModuleType, tmp_path: Path) -> None:
    """Reset can clear one dictionary mode without touching others."""
    path = tmp_path / "stats.json"
    manager = app.StatsManager(str(path))
    manager.record_game("start", won=True, attempts=1, hint_used=True)
    manager.record_game("middle", won=True, attempts=2, hint_used=False)

    manager.reset("start")

    assert manager.mode_stats("start") == app.StatsManager._mode_defaults()
    assert manager.mode_stats("middle")["played"] == 1


def test_legacy_stats_file_is_migrated_to_start_mode(
    app: ModuleType, tmp_path: Path
) -> None:
    """Old single-stats format is loaded into the default dictionary mode."""
    path = tmp_path / "stats.json"
    path.write_text(
        json.dumps(
            {
                "played": 4,
                "wins": 3,
                "current_streak": 1,
                "max_streak": 2,
                "guesses": {"1": 1, "2": 1, "3": 1, "4": 0, "5": 0, "6": 0},
            }
        ),
        encoding="utf-8",
    )

    manager = app.StatsManager(str(path))

    assert manager.mode_stats("start")["played"] == 4
    assert manager.mode_stats("start")["wins"] == 3
    assert manager.mode_stats("start")["guesses"]["3"] == 1
    assert manager.mode_stats("middle") == app.StatsManager._mode_defaults()


def test_legacy_full_mode_stats_are_migrated_to_big(
    app: ModuleType, tmp_path: Path
) -> None:
    """Old per-mode stats key 'big' is migrated to 'big'."""
    path = tmp_path / "stats.json"
    path.write_text(
        json.dumps(
            {
                "version": 2,
                "modes": {
                    "big": {
                        "played": 2,
                        "wins": 1,
                        "current_streak": 1,
                        "max_streak": 1,
                        "guesses": {"1": 0, "2": 1, "3": 0, "4": 0, "5": 0, "6": 0},
                        "hint_games": 1,
                        "hint_wins": 1,
                    }
                },
            }
        ),
        encoding="utf-8",
    )

    manager = app.StatsManager(str(path))

    assert manager.mode_stats("big")["played"] == 2
    assert manager.mode_stats("big")["hint_wins"] == 1


def test_corrupt_stats_file_uses_defaults(app: ModuleType, tmp_path: Path) -> None:
    """A malformed statistics file does not prevent startup."""
    path = tmp_path / "stats.json"
    path.write_text("[]", encoding="utf-8")

    manager = app.StatsManager(str(path))
    assert manager.data == app.StatsManager._defaults()
