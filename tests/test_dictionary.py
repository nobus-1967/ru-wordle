"""Tests for dictionary loading, Yo handling, and lookup behavior."""

from __future__ import annotations

from pathlib import Path
from types import ModuleType


def write_dictionary(directory: Path, filename: str, words: tuple[str, ...]) -> None:
    """Write a newline-separated dictionary file for tests."""
    (directory / filename).write_text("\n".join(words) + "\n", encoding="utf-8")


def test_yo_words_are_merged_in_default_mode(app: ModuleType, tmp_path: Path) -> None:
    """Strict mode keeps Yo distinct while default mode folds it to Ye."""
    write_dictionary(tmp_path, "dict_start.txt", ("пчела", "пчёла", "клёст"))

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
    assert app.DICT_KEYS == ("start", "middle", "big")
    assert app.DICT_LABELS["start"] == "Начальный"
    assert app.DICT_LABELS["middle"] == "Средний"
    assert app.DICT_LABELS["big"] == "Большой"
    assert app.DICT_MODES[2] == ("big", "Большой", "dict_big.txt")


def test_dictionaries_are_independent(app: ModuleType, tmp_path: Path) -> None:
    """Start, middle, and big dictionaries use separate target buckets."""
    write_dictionary(tmp_path, "dict_start.txt", ("океан",))
    write_dictionary(tmp_path, "dict_middle.txt", ("город", "земля"))
    write_dictionary(tmp_path, "dict_big.txt", ("костя", "книга"))
    write_dictionary(tmp_path, "dict_proof.txt", ("океан", "город", "земля", "костя", "книга"))

    manager = app.DictionaryManager((str(tmp_path),))

    assert manager.active_words("start", False) == ["ОКЕАН"]
    assert manager.active_words("middle", False) == ["ГОРОД", "ЗЕМЛЯ"]
    assert manager.active_words("big", False) == ["КНИГА", "КОСТЯ"]
    assert manager.pick_target("start", False) == "ОКЕАН"
    assert manager.is_valid_guess("ГОРОД", "start", False) is True
    assert manager.is_valid_guess("КНИГА", "start", False) is True
    assert manager.is_valid_guess("КВАРК", "start", False) is False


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
    assert legacy.active_words("big", False) == ["СЛОВО"]


def test_pick_target_returns_word_from_active_dictionary(
    app: ModuleType, tmp_path: Path
) -> None:
    """The secret word always comes from the active word list."""
    write_dictionary(tmp_path, "dict_start.txt", ("костя", "книга"))
    manager = app.DictionaryManager((str(tmp_path),))

    target = manager.pick_target("start", False)
    assert target in manager.active_words("start", False)


def test_first_matching_search_directory_wins(app: ModuleType, tmp_path: Path) -> None:
    """Dictionary lookup uses the first directory containing the file."""
    first = tmp_path / "first"
    second = tmp_path / "second"
    first.mkdir()
    second.mkdir()
    write_dictionary(first, "dict_start.txt", ("солнц",))
    write_dictionary(second, "dict_start.txt", ("лунный",))

    manager = app.DictionaryManager((str(first), str(second)))
    assert manager.active_words("start", False) == ["СОЛНЦ"]


def test_proof_dictionary_validates_guesses_across_modes(
    app: ModuleType, tmp_path: Path
) -> None:
    """Proof dictionary accepts valid guesses even outside the selected target mode."""
    write_dictionary(tmp_path, "dict_start.txt", ("парта",))
    write_dictionary(tmp_path, "dict_middle.txt", ("парта", "книга"))
    write_dictionary(tmp_path, "dict_big.txt", ("парта", "книга", "земля"))
    write_dictionary(tmp_path, "dict_proof.txt", ("парта", "книга", "земля", "хобот"))

    manager = app.DictionaryManager((str(tmp_path),))

    assert manager.pick_target("start", False) == "ПАРТА"
    assert manager.is_valid_guess("ХОБОТ", "start", False) is True
    assert manager.is_valid_guess("КНИГА", "start", False) is True
    assert manager.is_valid_guess("КВАРК", "start", False) is False


def test_proof_dictionary_respects_strict_yo_mode(app: ModuleType, tmp_path: Path) -> None:
    """Proof dictionary follows E/Yo normalization rules in both modes."""
    write_dictionary(tmp_path, "dict_start.txt", ("пчела",))
    write_dictionary(tmp_path, "dict_middle.txt", ("пчела",))
    write_dictionary(tmp_path, "dict_big.txt", ("пчела",))
    write_dictionary(tmp_path, "dict_proof.txt", ("пчёла",))

    manager = app.DictionaryManager((str(tmp_path),))

    assert manager.is_valid_guess("ПЧЁЛА", "start", True) is True
    assert manager.is_valid_guess("ПЧЕЛА", "start", True) is False
    assert manager.is_valid_guess("ПЧЕЛА", "start", False) is True


def test_missing_proof_falls_back_to_target_union(app: ModuleType, tmp_path: Path) -> None:
    """When proof dictionary is missing, validation falls back to target dictionaries."""
    write_dictionary(tmp_path, "dict_start.txt", ("парта",))
    write_dictionary(tmp_path, "dict_middle.txt", ("парта", "книга"))
    write_dictionary(tmp_path, "dict_big.txt", ("парта", "книга", "земля"))

    manager = app.DictionaryManager((str(tmp_path),))

    assert manager.is_valid_guess("ПАРТА", "start", False) is True
    assert manager.is_valid_guess("КНИГА", "start", False) is True
    assert manager.is_valid_guess("ХОБОТ", "start", False) is False
