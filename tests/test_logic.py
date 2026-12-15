"""Tests for word normalization, guess evaluation, and generated CSS."""

from __future__ import annotations

from types import ModuleType


def test_normalize_word_handles_case_spaces_and_yo(app: ModuleType) -> None:
    """Normalization trims input and applies the selected Yo policy."""
    assert app.normalize_word("  пчёла\n") == "ПЧЕЛА"
    assert app.normalize_word("  пчёла\n", strict_yo=True) == "ПЧЁЛА"
    assert app.normalize_word("ёлка") == "ЕЛКА"


def test_evaluate_guess_marks_exact_positions(app: ModuleType) -> None:
    """An exact guess is fully correct."""
    assert app.WordleApp._evaluate_guess("КЛАСС", "КЛАСС") == ["tile-correct"] * 5


def test_evaluate_guess_marks_present_and_absent_letters(app: ModuleType) -> None:
    """Letters in the wrong position are present and unused letters are absent."""
    statuses = app.WordleApp._evaluate_guess("БГДВА", "АБВГД")
    assert statuses == ["tile-present"] * 5

    statuses = app.WordleApp._evaluate_guess("СЛОНО", "СЛОВО")
    assert statuses == [
        "tile-correct",
        "tile-correct",
        "tile-correct",
        "tile-absent",
        "tile-correct",
    ]


def test_evaluate_guess_handles_duplicate_letters(app: ModuleType) -> None:
    """Repeated letters consume only the remaining matching target letters."""
    statuses = app.WordleApp._evaluate_guess("БББВГ", "АББВГ")
    assert statuses == [
        "tile-absent",
        "tile-correct",
        "tile-correct",
        "tile-correct",
        "tile-correct",
    ]

    statuses = app.WordleApp._evaluate_guess("БАБВГ", "ББАВГ")
    assert statuses == [
        "tile-correct",
        "tile-present",
        "tile-present",
        "tile-correct",
        "tile-correct",
    ]


def test_dynamic_css_scales_tiles_and_keyboard(app: ModuleType) -> None:
    """Larger scale values produce larger tile fonts and keyboard buttons."""
    small = app.build_dynamic_css(75, "system")
    large = app.build_dynamic_css(150, "system")

    assert "font-size: 20px" in small
    assert "font-size: 39px" in large
    assert "min-height: 40px" in small
    assert "min-height: 81px" in large


def test_dynamic_css_escapes_custom_font_family(app: ModuleType) -> None:
    """Quotes in a custom font family are escaped in generated CSS."""
    css = app.build_dynamic_css(100, "sans", 'My "Font"')
    assert 'font-family: "My \\"Font\\"", sans-serif;' in css


def test_serif_family_detection(app: ModuleType) -> None:
    """Serif families are recognized by common name patterns."""
    assert app.is_serif_family("noto serif") is True
    assert app.is_serif_family("dejavu sans") is False
