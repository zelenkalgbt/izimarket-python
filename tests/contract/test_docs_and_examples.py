"""Contract checks for repository docs, LICENSE, version sync, and examples."""

from __future__ import annotations

import importlib.util
import py_compile
import re
import tomllib
from pathlib import Path

import izimarket

ROOT = Path(__file__).resolve().parents[2]
LINK_RE = re.compile(r"\]\(([^)#]+)\)")
SECRET_RE = re.compile(r"\b(?:izp|izs)_[A-Za-z0-9]{10,}\b")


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
        for target in LINK_RE.findall(text):
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            resolved = (doc.parent / target).resolve()
            if not resolved.exists():
                broken.append((str(doc.relative_to(ROOT)), target))
    assert not broken, f"Broken relative markdown links: {broken}"


def test_examples_compile_import_and_contain_no_secrets_or_private_imports() -> None:
    examples = sorted((ROOT / "docs" / "examples").glob("*.py"))
    assert len(examples) == 12

    for example in examples:
        source = example.read_text(encoding="utf-8")
        assert not SECRET_RE.search(source), f"Real-looking secret in {example.name}"
        assert "izimarket._http" not in source, (
            f"Example {example.name} should use public izimarket exports"
        )
        py_compile.compile(str(example), doraise=True)

        spec = importlib.util.spec_from_file_location(
            f"example_{example.stem}", example
        )
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        assert callable(module.main)
