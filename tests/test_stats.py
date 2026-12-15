"""Tests for statistics recording, persistence, and reset."""

from __future__ import annotations

import json
from pathlib import Path
from types import ModuleType


def test_defaults_contain_all_attempt_buckets(app: ModuleType, tmp_path: Path) -> None:
    """A fresh statistics file has zeroed counters for attempts one to six."""
    manager = app.StatsManager(str(tmp_path / "stats.json"))

    assert manager.data["played"] == 0
    assert manager.data["wins"] == 0
    assert manager.data["current_streak"] == 0
    assert manager.data["max_streak"] == 0
    assert manager.data["guesses"] == {str(i): 0 for i in range(1, app.MAX_ATTEMPTS + 1)}


def test_record_game_updates_streaks_and_attempt_counts(
    app: ModuleType, tmp_path: Path
) -> None:
    """Wins extend streaks, losses reset them, and attempts are counted."""
    path = tmp_path / "stats.json"
    manager = app.StatsManager(str(path))

    manager.record_game(won=True, attempts=3)
    manager.record_game(won=True, attempts=1)
    manager.record_game(won=False)
    manager.record_game(won=True, attempts=2)

    assert manager.data["played"] == 4
    assert manager.data["wins"] == 3
    assert manager.data["current_streak"] == 1
    assert manager.data["max_streak"] == 2
    assert manager.data["guesses"]["1"] == 1
    assert manager.data["guesses"]["2"] == 1
    assert manager.data["guesses"]["3"] == 1
    assert manager.data["guesses"]["6"] == 0

    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["max_streak"] == 2


def test_reset_clears_persisted_statistics(app: ModuleType, tmp_path: Path) -> None:
    """Reset restores defaults on disk and in memory."""
    path = tmp_path / "stats.json"
    manager = app.StatsManager(str(path))
    manager.record_game(won=True, attempts=1)

    manager.reset()

    assert manager.data == app.StatsManager._defaults()
    assert json.loads(path.read_text(encoding="utf-8")) == app.StatsManager._defaults()


def test_corrupt_stats_file_uses_defaults(app: ModuleType, tmp_path: Path) -> None:
    """A malformed statistics file does not prevent startup."""
    path = tmp_path / "stats.json"
    path.write_text("[]", encoding="utf-8")

    manager = app.StatsManager(str(path))
    assert manager.data == app.StatsManager._defaults()
