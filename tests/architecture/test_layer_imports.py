"""AST-enforced one-way layer dependency rules."""

from __future__ import annotations

import ast
from pathlib import Path

SRC_ROOT = Path(__file__).resolve().parents[2] / "src" / "izimarket"


def _imported_modules(file_path: Path) -> set[str]:
    tree = ast.parse(file_path.read_text(encoding="utf-8"), filename=str(file_path))
    imports: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.add(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            imports.add(node.module)
    return imports


def _is_under(module: str, prefix: str) -> bool:
    return module == prefix or module.startswith(f"{prefix}.")


def _assert_no_forbidden_imports(
    file_path: Path,
    forbidden_prefixes: tuple[str, ...],
) -> None:
    imports = _imported_modules(file_path)
    violations = sorted(
        mod
        for mod in imports
        if any(_is_under(mod, prefix) for prefix in forbidden_prefixes)
    )
    rel = file_path.relative_to(SRC_ROOT)
    assert not violations, f"{rel} has forbidden imports: {violations}"


def test_secrets_has_no_internal_or_third_party_imports() -> None:
    _assert_no_forbidden_imports(
        SRC_ROOT / "_secrets.py",
        ("izimarket", "httpx", "pydantic"),
    )


def test_types_stays_transport_and_api_agnostic() -> None:
    _assert_no_forbidden_imports(
        SRC_ROOT / "types.py",
        (
            "izimarket._endpoints",
            "izimarket._http",
            "izimarket._protocol",
            "izimarket.client",
            "izimarket.errors",
            "izimarket.models",
            "izimarket.pagination",
            "izimarket.resources",
            "izimarket.retry",
            "izimarket.webhooks",
            "httpx",
            "pydantic",
        ),
    )


def test_errors_stays_transport_and_api_agnostic() -> None:
    _assert_no_forbidden_imports(
        SRC_ROOT / "errors.py",
        (
            "izimarket._endpoints",
            "izimarket._http",
            "izimarket._protocol",
            "izimarket.client",
            "izimarket.models",
            "izimarket.pagination",
            "izimarket.resources",
            "izimarket.retry",
            "izimarket.webhooks",
            "httpx",
            "pydantic",
        ),
    )


def test_http_layer_does_not_depend_on_api_modules_or_webhooks() -> None:
    http_dir = SRC_ROOT / "_http"
    files = sorted(http_dir.glob("*.py"))
    assert files, "Expected _http modules to exist"
    for file_path in files:
        _assert_no_forbidden_imports(
            file_path,
            (
                "izimarket._endpoints",
                "izimarket._protocol",
                "izimarket.client",
                "izimarket.models",
                "izimarket.resources",
                "izimarket.webhooks",
            ),
        )


def test_protocol_does_not_depend_on_models_endpoints_or_resources() -> None:
    proto_dir = SRC_ROOT / "_protocol"
    files = sorted(proto_dir.glob("*.py"))
    assert files, "Expected _protocol modules to exist"
    for file_path in files:
        _assert_no_forbidden_imports(
            file_path,
            (
                "izimarket.models",
                "izimarket._endpoints",
                "izimarket.resources",
            ),
        )


def test_utilities_and_webhooks_respect_layer_boundaries() -> None:
    for util_name in ("pagination.py", "retry.py"):
        _assert_no_forbidden_imports(
            SRC_ROOT / util_name,
            (
                "izimarket._endpoints",
                "izimarket._http",
                "izimarket._protocol",
                "izimarket.client",
                "izimarket.models",
                "izimarket.resources",
                "izimarket.webhooks",
                "httpx",
                "pydantic",
            ),
        )

    webhooks_dir = SRC_ROOT / "webhooks"
    assert webhooks_dir.exists()
    for file_path in sorted(webhooks_dir.glob("*.py")):
        _assert_no_forbidden_imports(
            file_path,
            (
                "izimarket._endpoints",
                "izimarket._http",
                "izimarket._protocol",
                "izimarket.client",
                "izimarket.models",
                "izimarket.pagination",
                "izimarket.resources",
                "izimarket.retry",
                "httpx",
                "pydantic",
            ),
        )


def test_models_and_endpoints_rules_when_present() -> None:
    models_dir = SRC_ROOT / "models"
    if models_dir.exists():
        for file_path in models_dir.rglob("*.py"):
            _assert_no_forbidden_imports(
                file_path,
                (
                    "httpx",
                    "izimarket._http",
                    "izimarket._endpoints",
                    "izimarket._protocol",
                    "izimarket.resources",
                ),
            )

    endpoints_dir = SRC_ROOT / "_endpoints"
    if endpoints_dir.exists():
        for file_path in endpoints_dir.rglob("*.py"):
            _assert_no_forbidden_imports(file_path, ("izimarket.resources",))
            tree = ast.parse(
                file_path.read_text(encoding="utf-8"),
                filename=str(file_path),
            )
            async_defs = [
                node.name
                for node in ast.walk(tree)
                if isinstance(node, ast.AsyncFunctionDef)
            ]
            assert not async_defs, (
                f"{file_path.relative_to(SRC_ROOT)} must stay sync/async-agnostic: "
                f"found async def {async_defs}"
            )
