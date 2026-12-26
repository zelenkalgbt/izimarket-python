"""Tests for ``scripts/diff_openapi.py`` change classification."""

from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path
from typing import Any

SCRIPT_PATH = Path(__file__).resolve().parents[2] / "scripts" / "diff_openapi.py"
SPEC_PATH = Path(__file__).resolve().parents[2] / "izimarket-openapi.json"


def _load_diff_module() -> Any:
    spec = importlib.util.spec_from_file_location("diff_openapi", SCRIPT_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    import sys

    sys.modules["diff_openapi"] = module
    spec.loader.exec_module(module)
    return module


def test_diff_openapi_classifies_breaking_additive_contradiction_and_docs() -> None:
    diff_mod = _load_diff_module()
    base_spec: dict[str, Any] = {
        "openapi": "3.1.0",
        "servers": [{"url": "https://api.izi.market"}],
        "components": {
            "securitySchemes": {"publicApiKey": {"type": "http", "scheme": "bearer"}},
            "parameters": {
                "IdempotencyKey": {
                    "name": "Idempotency-Key",
                    "in": "header",
                    "required": False,
                }
            },
            "schemas": {
                "Product": {
                    "type": "object",
                    "required": ["id"],
                    "properties": {
                        "id": {"type": "string"},
                        "status": {"type": "string", "enum": ["draft", "active"]},
                    },
                }
            },
        },
        "paths": {
            "/api/public/v1/products": {
                "get": {
                    "responses": {"200": {}},
                }
            }
        },
    }

    assert diff_mod.diff_specs(base_spec, copy.deepcopy(base_spec)) == []

    docs_only = copy.deepcopy(base_spec)
    docs_only["info"] = {"description": "updated prose"}
    findings = diff_mod.diff_specs(base_spec, docs_only)
    assert [f.severity for f in findings] == ["DOCS_ONLY"]
    assert diff_mod.recommend_bump(findings) == "NONE"

    additive = copy.deepcopy(base_spec)
    additive["components"]["schemas"]["Product"]["properties"]["status"]["enum"].append(
        "archived"
    )
    additive["paths"]["/api/public/v1/reviews"] = {"get": {"responses": {"200": {}}}}
    add_findings = diff_mod.diff_specs(base_spec, additive)
    assert {f.severity for f in add_findings} == {"ADDITIVE"}
    assert diff_mod.recommend_bump(add_findings) == "MINOR"

    breaking = copy.deepcopy(base_spec)
    breaking["components"]["schemas"]["Product"]["properties"]["status"]["enum"].remove(
        "active"
    )
    del breaking["paths"]["/api/public/v1/products"]
    brk_findings = diff_mod.diff_specs(base_spec, breaking)
    assert "BREAKING" in {f.severity for f in brk_findings}
    assert diff_mod.recommend_bump(brk_findings).startswith("MAJOR")

    contradiction = copy.deepcopy(base_spec)
    contradiction["paths"]["/api/public/v1/bulk"] = {
        "post": {
            "description": "`Idempotency-Key` is required",
            "parameters": [{"$ref": "#/components/parameters/IdempotencyKey"}],
            "responses": {"200": {}},
        }
    }
    contra_findings = diff_mod.diff_specs(base_spec, contradiction)
    assert "CONTRADICTION" in {f.severity for f in contra_findings}


def test_diff_openapi_reports_identical_for_current_spec(capsys: Any) -> None:
    diff_mod = _load_diff_module()
    exit_code = diff_mod.main(["--old", str(SPEC_PATH), "--new", str(SPEC_PATH)])
    assert exit_code == 0
    assert "NO_CHANGE" in capsys.readouterr().out

    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    findings: list[Any] = []
    diff_mod._check_contradictions(spec, findings)
    assert any(
        f.severity == "CONTRADICTION" and "/products/bulk-create" in f.location
        for f in findings
    )
