"""Tests for dictionary loading, Yo handling, and lookup behavior."""

from __future__ import annotations

from pathlib import Path
from types import ModuleType


def write_dictionary(directory: Path, filename: str, words: tuple[str, ...]) -> None:
    """Write a newline-separated dictionary file for tests."""
    (directory / filename).write_text("\n".join(words) + "\n", encoding="utf-8")


def test_yo_words_are_merged_in_default_mode(app: ModuleType, tmp_path: Path) -> None:
    """Strict mode keeps Yo distinct while default mode folds it to Ye."""
    write_dictionary(tmp_path, "words_start.txt", ("пчела", "пчёла", "клёст"))

    manager = app.DictionaryManager((str(tmp_path),))

    assert manager.word_count("start", True) == 3
    assert manager.active_words("start", True) == ["КЛЁСТ", "ПЧЁЛА", "ПЧЕЛА"]
    assert manager.word_count("start", False) == 2
    assert manager.active_words("start", False) == ["КЛЕСТ", "ПЧЕЛА"]

    assert manager.is_valid_guess("КЛЁСТ", "start", True) is True
    assert manager.is_valid_guess("КЛЁСТ", "start", False) is False
    assert manager.is_valid_guess("ПЧЁЛА", "start", True) is True
    assert manager.is_valid_guess("ПЧЁЛА", "start", False) is False
    assert manager.is_valid_guess("ПЧЕЛА", "start", False) is True


def test_dictionary_modes_are_configured(app: ModuleType) -> None:
    """Dictionary modes expose the expected keys, labels, and file names."""
    assert app.DICT_KEYS == ("start", "middle", "full")
    assert app.DICT_LABELS["middle"] == "Средний"
    assert app.DICT_MODES[1] == ("middle", "Средний", "words_middle.txt")


def test_dictionaries_are_independent(app: ModuleType, tmp_path: Path) -> None:
    """Training, middle, and full dictionaries use separate buckets."""
    write_dictionary(tmp_path, "words_start.txt", ("океан",))
    write_dictionary(tmp_path, "words_middle.txt", ("город", "земля"))
    write_dictionary(tmp_path, "words_full.txt", ("костя", "книга"))

    manager = app.DictionaryManager((str(tmp_path),))

    assert manager.active_words("start", False) == ["ОКЕАН"]
    assert manager.active_words("middle", False) == ["ГОРОД", "ЗЕМЛЯ"]
    assert manager.active_words("full", False) == ["КНИГА", "КОСТЯ"]
    assert manager.is_valid_guess("ГОРОД", "start", False) is False
    assert manager.is_valid_guess("ГОРОД", "middle", False) is True
    assert manager.is_valid_guess("КОСТЯ", "middle", False) is False
    assert manager.is_valid_guess("КОСТЯ", "full", False) is True


def test_missing_dictionary_falls_back_to_legacy_or_builtin(
    app: ModuleType, tmp_path: Path
) -> None:
    """Missing dictionary files fall back to legacy words or built-ins."""
    empty_dir = tmp_path / "empty"
    empty_dir.mkdir()
    builtin = app.DictionaryManager((str(empty_dir),))
    assert builtin.word_count("start", False) == len(app.FALLBACK_STRICT)

    legacy_dir = tmp_path / "legacy"
    legacy_dir.mkdir()
    write_dictionary(legacy_dir, "ru-words.txt", ("слово",))
    legacy = app.DictionaryManager((str(legacy_dir),))
    assert legacy.active_words("start", False) == ["СЛОВО"]
    assert legacy.active_words("full", False) == ["СЛОВО"]


def test_pick_target_returns_word_from_active_dictionary(
    app: ModuleType, tmp_path: Path
) -> None:
    """The secret word always comes from the active word list."""
    write_dictionary(tmp_path, "words_start.txt", ("костя", "книга"))
    manager = app.DictionaryManager((str(tmp_path),))

    target = manager.pick_target("start", False)
    assert target in manager.active_words("start", False)


def test_first_matching_search_directory_wins(app: ModuleType, tmp_path: Path) -> None:
    """Dictionary lookup uses the first directory containing the file."""
    first = tmp_path / "first"
    second = tmp_path / "second"
    first.mkdir()
    second.mkdir()
    write_dictionary(first, "words_start.txt", ("солнц",))
    write_dictionary(second, "words_start.txt", ("лунный",))

    manager = app.DictionaryManager((str(first), str(second)))
    assert manager.active_words("start", False) == ["СОЛНЦ"]
