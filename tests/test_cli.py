"""Tests for command-line behavior and packaging metadata."""

from __future__ import annotations

import hashlib
import re
import subprocess
import sys
from pathlib import Path


def test_version_flag_prints_current_version(root: Path) -> None:
    """The --version flag prints the full 1.4.0 release string and exits."""
    result = subprocess.run(
        [sys.executable, str(root / "src" / "ru-wordle.py"), "--version"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout.strip() == "Wordle (RU) 1.4.0 (2026.12)"


def test_pkgbuild_points_to_new_source_layout(root: Path) -> None:
    """PKGBUILD sources reference files under src/ and version 1.4.0."""
    pkgbuild = (root / "PKGBUILD").read_text(encoding="utf-8")

    assert "pkgver=1.4.0" in pkgbuild
    for filename in (
        "ru-wordle.py",
        "dict_start.txt",
        "dict_middle.txt",
        "dict_big.txt",
        "dict_proof.txt",
        "ru-wordle.svg",
    ):
        assert f'src/{filename}"' in pkgbuild


def test_pkgbuild_checksums_match_source_files(root: Path) -> None:
    """Every SHA-256 entry in PKGBUILD matches the current source file."""
    pkgbuild = (root / "PKGBUILD").read_text(encoding="utf-8")
    sums_block = re.search(r"sha256sums=\(([^)]*)\)", pkgbuild)
    assert sums_block is not None

    recorded = re.findall(r"[0-9a-f]{64}", sums_block.group(1))
    expected = [
        hashlib.sha256((root / "src" / filename).read_bytes()).hexdigest()
        for filename in (
            "ru-wordle.py",
            "dict_start.txt",
            "dict_middle.txt",
            "dict_big.txt",
            "dict_proof.txt",
            "ru-wordle.svg",
        )
    ]
    assert recorded == expected


def test_readme_documents_new_structure(root: Path) -> None:
    """README describes the src, assets, tests, and dist directories."""
    readme = (root / "README.md").read_text(encoding="utf-8")

    for entry in ("src/", "assets/", "tests/", "dist/"):
        assert entry in readme
    assert "distr/" not in readme
