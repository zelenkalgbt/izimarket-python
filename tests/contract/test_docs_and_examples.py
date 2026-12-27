"""Contract checks for repository docs, LICENSE, and version sync."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

import izimarket

ROOT = Path(__file__).resolve().parents[2]
LINK_RE = re.compile(r"\]\(([^)#]+)(?:#([^)]*))?\)")


def test_license_and_version_sync() -> None:
    license_text = (ROOT / "LICENSE").read_text(encoding="utf-8")
    assert "MIT License" in license_text
    assert "Copyright (c) 2026 zelenkalgbt" in license_text

    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert pyproject["project"]["version"] == izimarket.__version__
    assert pyproject["project"]["license"] == "MIT"


def test_all_markdown_relative_links_resolve() -> None:
    docs = [
        ROOT / "README.md",
        ROOT / "MAINTENANCE.md",
        *sorted((ROOT / "docs").glob("*.md")),
    ]
    broken: list[tuple[str, str]] = []
    for doc in docs:
        text = doc.read_text(encoding="utf-8")
        for target, _anchor in LINK_RE.findall(text):
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            if not target:
                continue
            resolved = (doc.parent / target).resolve()
            if not resolved.exists():
                broken.append((str(doc.relative_to(ROOT)), target))
    assert not broken, f"Broken relative markdown links: {broken}"
