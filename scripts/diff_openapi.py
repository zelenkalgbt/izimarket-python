#!/usr/bin/env python3
"""Compare two IziMarket OpenAPI specifications and classify contract diffs.

Implements the detection, classification, and SemVer steps in ``MAINTENANCE.md``
using only the Python standard library.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

HTTP_METHODS = ("get", "post", "put", "patch", "delete", "head", "options")


@dataclass(frozen=True, slots=True)
class DiffFinding:
    """Single classified difference between two OpenAPI specifications."""

    severity: str  # BREAKING | CONTRADICTION | ADDITIVE | DOCS_ONLY
    location: str
    message: str
    hint: str


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _operations(spec: dict[str, Any]) -> dict[tuple[str, str], dict[str, Any]]:
    ops: dict[tuple[str, str], dict[str, Any]] = {}
    for path, item in spec.get("paths", {}).items():
        if not isinstance(item, dict):
            continue
        for method in HTTP_METHODS:
            op = item.get(method)
            if isinstance(op, dict):
                ops[(method.upper(), path)] = op
    return ops


def _param_key(param: dict[str, Any], components: dict[str, Any]) -> tuple[str, str]:
    if "$ref" in param:
        name = param["$ref"].split("/")[-1]
        resolved = components.get("parameters", {}).get(name, {})
        return (str(resolved.get("in", "")), str(resolved.get("name", name)))
    return (str(param.get("in", "")), str(param.get("name", "")))


def _resolve_param(param: dict[str, Any], components: dict[str, Any]) -> dict[str, Any]:
    if "$ref" in param:
        name = param["$ref"].split("/")[-1]
        resolved = components.get("parameters", {}).get(name, {})
        return resolved if isinstance(resolved, dict) else {}
    return param


def _diff_enums(
    old_schema: dict[str, Any],
    new_schema: dict[str, Any],
    loc: str,
    *,
    is_request: bool,
    findings: list[DiffFinding],
) -> None:
    if "enum" in old_schema and "enum" in new_schema:
        old_vals = set(old_schema["enum"])
        new_vals = set(new_schema["enum"])
        removed = sorted(old_vals - new_vals, key=str)
        added = sorted(new_vals - old_vals, key=str)
        if removed:
            findings.append(
                DiffFinding(
                    "BREAKING",
                    loc,
                    f"Enum removed values: {removed}",
                    "Update enum in src/izimarket/models/",
                )
            )
        if added:
            sev = "ADDITIVE"
            hint = (
                "Open response enum survives at runtime; add member to model."
                if not is_request
                else "Request accepts Enum | str; add member to enum."
            )
            findings.append(DiffFinding(sev, loc, f"Enum added values: {added}", hint))


def _diff_schema(
    old_schema: dict[str, Any],
    new_schema: dict[str, Any],
    loc: str,
    *,
    is_request: bool,
    findings: list[DiffFinding],
) -> None:
    old_type = old_schema.get("type")
    new_type = new_schema.get("type")
    if old_type != new_type and old_type is not None and new_type is not None:
        findings.append(
            DiffFinding(
                "BREAKING",
                loc,
                f"Schema type changed: {old_type!r} -> {new_type!r}",
                "Update Pydantic model field type in src/izimarket/models/",
            )
        )

    _diff_enums(old_schema, new_schema, loc, is_request=is_request, findings=findings)

    old_req = set(old_schema.get("required", []))
    new_req = set(new_schema.get("required", []))
    added_req = sorted(new_req - old_req)
    removed_req = sorted(old_req - new_req)
    if added_req:
        findings.append(
            DiffFinding(
                "BREAKING",
                loc,
                f"Newly required fields: {added_req}",
                "Update model requiredness and callers.",
            )
        )
    if removed_req:
        findings.append(
            DiffFinding(
                "ADDITIVE" if is_request else "BREAKING",
                loc,
                f"No longer required fields: {removed_req}",
                "Update model optionality in src/izimarket/models/",
            )
        )

    old_props = old_schema.get("properties", {})
    new_props = new_schema.get("properties", {})
    if isinstance(old_props, dict) and isinstance(new_props, dict):
        for prop in sorted(set(old_props) - set(new_props)):
            findings.append(
                DiffFinding(
                    "BREAKING",
                    f"{loc}.{prop}",
                    "Property removed",
                    "Remove/deprecate field or add ACL alias if renamed.",
                )
            )
        for prop in sorted(set(new_props) - set(old_props)):
            sev = "BREAKING" if prop in new_req else "ADDITIVE"
            findings.append(
                DiffFinding(
                    sev,
                    f"{loc}.{prop}",
                    "Property added",
                    "Add field to src/izimarket/models/",
                )
            )
        for prop in sorted(set(old_props) & set(new_props)):
            if isinstance(old_props[prop], dict) and isinstance(new_props[prop], dict):
                _diff_schema(
                    old_props[prop],
                    new_props[prop],
                    f"{loc}.{prop}",
                    is_request=is_request,
                    findings=findings,
                )


def _check_contradictions(
    spec: dict[str, Any],
    findings: list[DiffFinding],
) -> None:
    components = spec.get("components", {})
    for (method, path), op in sorted(_operations(spec).items()):
        desc = str(op.get("description", "")).lower()
        for raw_param in op.get("parameters", []):
            if not isinstance(raw_param, dict):
                continue
            resolved = _resolve_param(raw_param, components)
            if (
                resolved.get("name") == "Idempotency-Key"
                and not resolved.get("required")
                and "idempotency-key` is required" in desc
            ):
                findings.append(
                    DiffFinding(
                        "CONTRADICTION",
                        f"{method} {path}",
                        "Description requires Idempotency-Key, "
                        "but parameter schema marks required=false",
                        "Keep idempotency_key required in _endpoints and verify live.",
                    )
                )


def diff_specs(
    old_spec: dict[str, Any],
    new_spec: dict[str, Any],
) -> list[DiffFinding]:
    """Compare parsed OpenAPI dicts and return classified findings."""
    if old_spec == new_spec:
        return []

    findings: list[DiffFinding] = []
    if old_spec.get("servers") != new_spec.get("servers"):
        findings.append(
            DiffFinding(
                "BREAKING",
                "servers",
                f"Servers changed: {old_spec.get('servers')} -> "
                f"{new_spec.get('servers')}",
                "Update src/izimarket/_protocol/constants.py",
            )
        )
    if old_spec.get("components", {}).get("securitySchemes") != new_spec.get(
        "components", {}
    ).get("securitySchemes"):
        findings.append(
            DiffFinding(
                "BREAKING",
                "components.securitySchemes",
                "Security schemes changed",
                "Update src/izimarket/_protocol/auth.py",
            )
        )

    old_ops = _operations(old_spec)
    new_ops = _operations(new_spec)
    old_components = old_spec.get("components", {})
    new_components = new_spec.get("components", {})

    for key in sorted(set(old_ops) - set(new_ops)):
        findings.append(
            DiffFinding(
                "BREAKING",
                f"{key[0]} {key[1]}",
                "Operation removed or renamed",
                "Deprecate/remove in _endpoints/ and resources/",
            )
        )
    for key in sorted(set(new_ops) - set(old_ops)):
        findings.append(
            DiffFinding(
                "ADDITIVE",
                f"{key[0]} {key[1]}",
                "Operation added",
                "Add model + _endpoints builder + sync/async/raw resource methods",
            )
        )

    for key in sorted(set(old_ops) & set(new_ops)):
        old_op = old_ops[key]
        new_op = new_ops[key]
        loc = f"{key[0]} {key[1]}"

        if bool(old_op.get("x-idempotent")) != bool(new_op.get("x-idempotent")):
            findings.append(
                DiffFinding(
                    "BREAKING" if new_op.get("x-idempotent") else "ADDITIVE",
                    loc,
                    "x-idempotent flag changed",
                    "Update idempotency_key parameter in _endpoints/ and resources/",
                )
            )
        if old_op.get("x-scope") != new_op.get("x-scope"):
            findings.append(
                DiffFinding(
                    "BREAKING",
                    loc,
                    f"x-scope changed: {old_op.get('x-scope')} -> "
                    f"{new_op.get('x-scope')}",
                    "Document scope change and verify contract tests.",
                )
            )

        old_params = {
            _param_key(p, old_components): _resolve_param(p, old_components)
            for p in old_op.get("parameters", [])
            if isinstance(p, dict)
        }
        new_params = {
            _param_key(p, new_components): _resolve_param(p, new_components)
            for p in new_op.get("parameters", [])
            if isinstance(p, dict)
        }
        for pk in sorted(set(old_params) - set(new_params)):
            findings.append(
                DiffFinding(
                    "BREAKING",
                    f"{loc} param {pk[0]}:{pk[1]}",
                    "Parameter removed",
                    "Remove/deprecate parameter in _endpoints/ and resources/",
                )
            )
        for pk in sorted(set(new_params) - set(old_params)):
            sev = "BREAKING" if new_params[pk].get("required") else "ADDITIVE"
            findings.append(
                DiffFinding(
                    sev,
                    f"{loc} param {pk[0]}:{pk[1]}",
                    "Parameter added",
                    "Add parameter in _endpoints/ and resources/",
                )
            )

        old_2xx = sorted(k for k in old_op.get("responses", {}) if k.startswith("2"))
        new_2xx = sorted(k for k in new_op.get("responses", {}) if k.startswith("2"))
        if old_2xx != new_2xx:
            findings.append(
                DiffFinding(
                    "BREAKING",
                    loc,
                    f"2xx statuses changed: {old_2xx} -> {new_2xx}",
                    "Update expected_statuses / response_kind in _endpoints/",
                )
            )

    old_schemas = old_spec.get("components", {}).get("schemas", {})
    new_schemas = new_spec.get("components", {}).get("schemas", {})
    for name in sorted(set(old_schemas) - set(new_schemas)):
        findings.append(
            DiffFinding(
                "BREAKING",
                f"components.schemas.{name}",
                "Schema removed",
                "Check src/izimarket/models/ references.",
            )
        )
    for name in sorted(set(new_schemas) - set(old_schemas)):
        findings.append(
            DiffFinding(
                "ADDITIVE",
                f"components.schemas.{name}",
                "Schema added",
                "Add model in src/izimarket/models/",
            )
        )
    for name in sorted(set(old_schemas) & set(new_schemas)):
        is_req = name.endswith(("Create", "Update", "Write", "Put", "Add", "Copy"))
        _diff_schema(
            old_schemas[name],
            new_schemas[name],
            f"components.schemas.{name}",
            is_request=is_req,
            findings=findings,
        )

    _check_contradictions(new_spec, findings)

    if not findings:
        findings.append(
            DiffFinding(
                "DOCS_ONLY",
                "info/descriptions",
                "JSON changed without structural path/schema differences",
                "Inspect prose changes manually; likely no code or version bump.",
            )
        )
    return findings


def recommend_bump(findings: list[DiffFinding]) -> str:
    """Return recommended SemVer bump from classified findings."""
    severities = {f.severity for f in findings}
    if "BREAKING" in severities:
        return "MAJOR (or MINOR while on 0.x)"
    if "ADDITIVE" in severities:
        return "MINOR"
    return "NONE"


def _load_git_file(git_ref: str, path: str) -> bytes:
    proc = subprocess.run(  # noqa: S603
        ["git", "show", f"{git_ref}:{path}"],  # noqa: S607
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        raise SystemExit(
            f"Failed to read {git_ref}:{path}: {proc.stderr.decode().strip()}"
        )
    return proc.stdout


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for comparing OpenAPI spec revisions."""
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--old", type=Path, help="Path to previous OpenAPI JSON file.")
    group.add_argument("--git-ref", help="Git ref holding previous spec (e.g. HEAD).")
    parser.add_argument(
        "--new",
        type=Path,
        default=Path("izimarket-openapi.json"),
        help="Path to new OpenAPI JSON file.",
    )
    args = parser.parse_args(argv)

    old_bytes = (
        args.old.read_bytes()
        if args.old is not None
        else _load_git_file(args.git_ref, args.new.as_posix())
    )
    new_bytes = args.new.read_bytes()

    if _sha256_bytes(old_bytes) == _sha256_bytes(new_bytes):
        print("NO_CHANGE (identical SHA-256)")
        return 0

    old_spec = json.loads(old_bytes.decode("utf-8"))
    new_spec = json.loads(new_bytes.decode("utf-8"))
    if old_spec == new_spec:
        print("NO_CHANGE (structurally identical JSON; formatting only)")
        return 0

    findings = diff_specs(old_spec, new_spec)
    print(f"Recommended SemVer bump: {recommend_bump(findings)}")
    for finding in findings:
        print(
            f"[{finding.severity}] {finding.location}: "
            f"{finding.message} -> {finding.hint}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
