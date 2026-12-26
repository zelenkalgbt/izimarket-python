"""Verify lockstep signature parity across sync, async, and raw resource APIs."""

from __future__ import annotations

import inspect
from collections.abc import Mapping
from typing import Any

from izimarket.client import AsyncIziMarketClient, IziMarketClient
from izimarket.resources._base import AsyncResource, SyncResource


def _public_methods(obj: object) -> dict[str, inspect.Signature]:
    methods: dict[str, inspect.Signature] = {}
    for name, member in inspect.getmembers(obj, predicate=inspect.ismethod):
        if name.startswith("_"):
            continue
        sig = inspect.signature(member)
        # Normalize return annotation away; only parameter parity is compared here.
        methods[name] = sig.replace(return_annotation=inspect.Signature.empty)
    return methods


def _resource_map(client: object, base: type[Any]) -> Mapping[str, Any]:
    return {
        name: value
        for name, value in vars(client).items()
        if not name.startswith("_") and isinstance(value, base)
    }


def _assert_signatures_match(
    left_label: str,
    left: dict[str, inspect.Signature],
    right_label: str,
    right: dict[str, inspect.Signature],
) -> None:
    assert set(left) == set(right), (
        f"Method mismatch between {left_label} ({sorted(left)}) "
        f"and {right_label} ({sorted(right)})"
    )
    for name in sorted(left):
        left_params = [
            (p.name, p.kind, p.default) for p in left[name].parameters.values()
        ]
        right_params = [
            (p.name, p.kind, p.default) for p in right[name].parameters.values()
        ]
        assert left_params == right_params, (
            f"Signature mismatch on .{name}(): "
            f"{left_label}={left_params} vs {right_label}={right_params}"
        )


def test_sync_async_and_raw_resource_parity() -> None:
    sync_client = IziMarketClient("izp_parity_test_key")
    async_client = AsyncIziMarketClient("izp_parity_test_key")
    try:
        sync_resources = _resource_map(sync_client, SyncResource)
        async_resources = _resource_map(async_client, AsyncResource)
        assert sync_resources, "Expected at least one resource namespace"
        assert set(sync_resources) == set(async_resources)

        for name in sorted(sync_resources):
            sync_res = sync_resources[name]
            async_res = async_resources[name]
            sync_methods = _public_methods(sync_res)
            async_methods = _public_methods(async_res)
            raw_sync_methods = _public_methods(sync_res.raw)
            raw_async_methods = _public_methods(async_res.raw)

            _assert_signatures_match(
                f"sync.{name}", sync_methods, f"async.{name}", async_methods
            )
            _assert_signatures_match(
                f"sync.{name}", sync_methods, f"sync.{name}.raw", raw_sync_methods
            )
            _assert_signatures_match(
                f"async.{name}",
                async_methods,
                f"async.{name}.raw",
                raw_async_methods,
            )

        for method_name in ("request", "request_raw"):
            sync_sig = inspect.signature(getattr(sync_client, method_name))
            async_sig = inspect.signature(getattr(async_client, method_name))
            sync_params = [
                (p.name, p.kind, p.default) for p in sync_sig.parameters.values()
            ]
            async_params = [
                (p.name, p.kind, p.default) for p in async_sig.parameters.values()
            ]
            assert sync_params == async_params, (
                f"Client .{method_name}() signature mismatch"
            )
    finally:
        sync_client.close()
