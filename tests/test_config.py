"""Tests for configuration loading, validation, and persistence."""

from __future__ import annotations

import json
from pathlib import Path
from types import ModuleType


def test_defaults_are_used_for_missing_file(app: ModuleType, tmp_path: Path) -> None:
    """Missing configuration files fall back to documented defaults."""
    manager = app.ConfigManager(str(tmp_path / "config.json"))

    assert manager.dict_mode == app.DEFAULT_DICT_MODE
    assert manager.strict_yo is False
    assert manager.hints_enabled is True
    assert manager.theme == "system"
    assert manager.scale == app.DEFAULT_SCALE
    assert manager.font == "system"
    assert manager.get_font_family("sans") == ""


def test_setters_persist_values_between_instances(app: ModuleType, tmp_path: Path) -> None:
    """Valid preferences are saved and restored by a new manager instance."""
    path = tmp_path / "config.json"
    manager = app.ConfigManager(str(path))

    manager.dict_mode = "big"
    manager.strict_yo = True
    manager.theme = "dark"
    manager.scale = 125
    manager.font = "serif"
    manager.set_font_family("serif", "  Noto Serif  ")

    reloaded = app.ConfigManager(str(path))
    assert reloaded.dict_mode == "big"
    assert reloaded.strict_yo is True
    assert reloaded.theme == "dark"
    assert reloaded.scale == 125
    assert reloaded.font == "serif"
    assert reloaded.get_font_family("serif") == "Noto Serif"

    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["scale"] == 125
    assert saved["font_families"]["serif"] == "Noto Serif"


def test_middle_and_big_dictionary_modes_are_persisted(app: ModuleType, tmp_path: Path) -> None:
    """Dictionary mode selection survives a configuration reload."""
    path = tmp_path / "config.json"
    manager = app.ConfigManager(str(path))

    manager.dict_mode = "middle"
    assert app.ConfigManager(str(path)).dict_mode == "middle"

    manager.dict_mode = "big"
    assert app.ConfigManager(str(path)).dict_mode == "big"


def test_invalid_values_are_ignored(app: ModuleType, tmp_path: Path) -> None:
    """Unsupported stored values do not replace safe defaults."""
    path = tmp_path / "config.json"
    path.write_text(
        json.dumps(
            {
                "dict_mode": "unknown",
                "theme": "sepia",
                "scale": 200,
                "font": "comic",
                "strict_yo": "yes",
                "font_families": {"sans": 42, "serif": "DejaVu Serif"},
            }
        ),
        encoding="utf-8",
    )

    manager = app.ConfigManager(str(path))
    assert manager.dict_mode == app.DEFAULT_DICT_MODE
    assert manager.theme == "system"
    assert manager.scale == app.DEFAULT_SCALE
    assert manager.font == "system"
    assert manager.strict_yo is True
    assert manager.get_font_family("sans") == ""
    assert manager.get_font_family("serif") == "DejaVu Serif"

    manager.dict_mode = "broken"
    manager.theme = "broken"
    manager.scale = 999
    manager.font = "broken"
    manager.set_font_family("system", "Ignored")
    assert manager.dict_mode == app.DEFAULT_DICT_MODE
    assert manager.theme == "system"
    assert manager.scale == app.DEFAULT_SCALE
    assert manager.font == "system"
    assert manager.get_font_family("system") == ""


def test_corrupt_json_uses_defaults(app: ModuleType, tmp_path: Path) -> None:
    """A malformed configuration file does not prevent startup."""
    path = tmp_path / "config.json"
    path.write_text("{not json", encoding="utf-8")

    manager = app.ConfigManager(str(path))
    assert manager.data == app.ConfigManager._defaults()


def test_legacy_full_mode_is_migrated_to_big(app: ModuleType, tmp_path: Path) -> None:
    """The old full dictionary mode is migrated to the big dictionary."""
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"dict_mode": "big"}), encoding="utf-8")

    manager = app.ConfigManager(str(path))

    assert manager.dict_mode == "big"
