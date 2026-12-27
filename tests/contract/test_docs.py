"""Contract checks for repository docs, signatures, LICENSE, and version sync."""

from __future__ import annotations

import ast
import inspect
import re
import textwrap
import tomllib
from pathlib import Path

import izimarket
from izimarket.client import IziMarketClient

ROOT = Path(__file__).resolve().parents[2]
LINK_RE = re.compile(r"\]\(([^)#]+)(?:#([^)]*))?\)")
PYTHON_BLOCK_RE = re.compile(r"```python\n(.*?)```", flags=re.S)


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


def test_docs_python_snippets_parse() -> None:
    paths = [
        ROOT / "README.md",
        ROOT / "docs" / "README.md",
        ROOT / "docs" / "guide.md",
        ROOT / "docs" / "helpers.md",
    ]
    errors: list[str] = []
    for path in paths:
        text = path.read_text(encoding="utf-8")
        for idx, block in enumerate(PYTHON_BLOCK_RE.findall(text), start=1):
            snippet = textwrap.dedent(block)
            # Skip constructor signature stub block in docs/guide.md.
            if snippet.lstrip().startswith("IziMarketClient("):
                continue
            if re.search(r"^\s*return\b", snippet, flags=re.M):
                snippet = "def _snippet() -> object:\n" + textwrap.indent(
                    snippet, "    "
                )
            try:
                ast.parse(snippet)
            except SyntaxError as exc:
                errors.append(f"{path.relative_to(ROOT)} block #{idx}: {exc.msg}")
    assert not errors, f"Invalid Python doc snippets: {errors}"


def test_docs_resources_signatures_match_client() -> None:
    res_md = (ROOT / "docs" / "resources.md").read_text(encoding="utf-8")
    blocks = PYTHON_BLOCK_RE.findall(res_md)
    assert len(blocks) == 48

    client = IziMarketClient("izp_docs_contract_key")
    try:
        for block in blocks:
            match = re.match(r"^client\.([a-z]+)\.([a-z_]+)\(", block.strip())
            assert match is not None, f"Unparsed signature block: {block!r}"
            resource_name, method_name = match.group(1), match.group(2)
            method = getattr(getattr(client, resource_name), method_name)
            sig = inspect.signature(method)

            start = block.index("(")
            depth = 0
            end = -1
            for i, ch in enumerate(block[start:], start):
                if ch == "(":
                    depth += 1
                elif ch == ")":
                    depth -= 1
                    if depth == 0:
                        end = i
                        break
            assert end != -1, f"Unbalanced parens in {resource_name}.{method_name}"

            inner = block[start + 1 : end].strip()
            doc_params: list[str] = []
            if inner:
                depth = 0
                current: list[str] = []
                for ch in inner:
                    if ch in "([":
                        depth += 1
                    elif ch in ")]":
                        depth -= 1
                    if ch == "," and depth == 0:
                        token = "".join(current).strip()
                        if token and token != "*":
                            doc_params.append(token.split(":", 1)[0].strip())
                        current = []
                    else:
                        current.append(ch)
                token = "".join(current).strip()
                if token and token != "*":
                    doc_params.append(token.split(":", 1)[0].strip())

            assert doc_params == list(sig.parameters.keys()), (
                f"Parameter mismatch on {resource_name}.{method_name}"
            )
            ret_match = re.search(r"->\s*(.+)$", block[end + 1 :].strip(), flags=re.S)
            assert ret_match is not None, (
                f"Missing return annotation on {resource_name}.{method_name}"
            )
            doc_ret = re.sub(r"\s+", " ", ret_match.group(1).strip())
            actual_ret = re.sub(r"\s+", " ", str(sig.return_annotation).strip())
            assert doc_ret == actual_ret, (
                f"Return annotation mismatch on {resource_name}.{method_name}: "
                f"{doc_ret!r} != {actual_ret!r}"
            )
    finally:
        client.close()
