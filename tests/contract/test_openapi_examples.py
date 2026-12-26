"""Validate OpenAPI refusal and component examples against Pydantic models."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from izimarket.models.common import Refusal

SPEC_PATH = Path(__file__).resolve().parents[2] / "izimarket-openapi.json"


def _collect_refusal_examples(spec: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    found: list[tuple[str, dict[str, Any]]] = []
    for path, item in spec["paths"].items():
        for method in ("get", "post", "put", "patch", "delete"):
            if method not in item:
                continue
            for status_str, resp in item[method].get("responses", {}).items():
                if status_str.startswith("2") or status_str == "304":
                    continue
                if "$ref" in resp:
                    resp = spec["components"]["responses"][resp["$ref"].split("/")[-1]]
                for media in resp.get("content", {}).values():
                    for name, ex in (media.get("examples") or {}).items():
                        if "$ref" in ex:
                            ex = spec["components"]["examples"][
                                ex["$ref"].split("/")[-1]
                            ]
                        value = ex.get("value")
                        if isinstance(value, dict) and value.get("status") is False:
                            found.append(
                                (f"{method} {path} {status_str}:{name}", value)
                            )
    return found


def test_all_openapi_refusal_examples_validate_against_refusal_model() -> None:
    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    examples = _collect_refusal_examples(spec)
    assert len(examples) >= 69

    for label, payload in examples:
        model = Refusal.model_validate(payload)
        assert model.status is False, label
        assert model.data.code, label
        assert isinstance(model.extra_details(), dict), label
