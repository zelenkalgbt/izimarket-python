"""Unit and OpenAPI-replay tests for ``izimarket._protocol``."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx
import pytest

from izimarket._http.request import RequestSpec, identity_parser
from izimarket._http.transport import AsyncTransport, SyncTransport
from izimarket._protocol import (
    API_PREFIX,
    CODE_REGISTRY,
    DEFAULT_BASE_URL,
    STATUS_REGISTRY,
    BearerApiKeyAuth,
    EnvelopeCodec,
    ErrorMapper,
    HeaderParser,
    make_codecs,
)
from izimarket.errors import (
    AccountBlockedError,
    AccountEmailError,
    APIValidationError,
    AuthenticationError,
    ConflictError,
    ForbiddenError,
    IdempotencyConflictError,
    IdempotencyInProgressError,
    IziMarketAPIError,
    MaintenanceError,
    NotFoundError,
    RateLimitError,
    ResponseDecodeError,
    SalesRestrictedError,
    ScopeMissingError,
    StaleVersionError,
    VariantExpectedError,
)

SPEC_PATH = Path(__file__).resolve().parents[2] / "izimarket-openapi.json"


def _load_openapi_refusals() -> list[tuple[int, dict[str, Any]]]:
    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    refusals: dict[tuple[int, str], dict[str, Any]] = {}
    for item in spec["paths"].values():
        for method in ("get", "post", "put", "patch", "delete"):
            if method not in item:
                continue
            for status_str, resp in item[method].get("responses", {}).items():
                if status_str.startswith("2") or status_str == "304":
                    continue
                if "$ref" in resp:
                    resp = spec["components"]["responses"][resp["$ref"].split("/")[-1]]
                for media in resp.get("content", {}).values():
                    for example in (media.get("examples") or {}).values():
                        if "$ref" in example:
                            example = spec["components"]["examples"][
                                example["$ref"].split("/")[-1]
                            ]
                        value = example.get("value")
                        if (
                            isinstance(value, dict)
                            and isinstance(value.get("data"), dict)
                            and isinstance(value["data"].get("code"), str)
                        ):
                            key = (int(status_str), value["data"]["code"])
                            refusals.setdefault(key, value)
    return [(status, payload) for (status, _), payload in sorted(refusals.items())]


def test_bearer_auth_applies_header_and_masks_repr() -> None:
    secret = "izp_secret_v1_abcdef"
    auth = BearerApiKeyAuth(secret)
    headers: dict[str, str] = {}
    auth.apply(headers)

    assert headers == {"Authorization": f"Bearer {secret}"}
    assert secret not in repr(auth)
    assert secret not in str(auth)


def test_envelope_codec_unwraps_and_rejects_malformed_envelopes() -> None:
    codec = EnvelopeCodec()
    parser = HeaderParser()
    meta = parser.parse(200, {"X-Log-Id": "5274630918372615"})

    assert codec.unwrap({"status": True, "data": {"ok": 1}}, metadata=meta) == {"ok": 1}
    assert codec.unwrap({"status": True, "data": None}, metadata=meta) is None
    assert codec.unwrap({"status": True, "data": []}, metadata=meta) == []
    assert codec.is_refusal({"status": False, "data": {"code": "x"}}) is True
    assert codec.is_refusal({"status": True, "data": {}}) is False

    for bad in (
        ["not", "an", "object"],
        {"status": "true", "data": {}},
        {"status": True},
        {"status": False, "data": {}},
    ):
        with pytest.raises(ResponseDecodeError) as exc_info:
            codec.unwrap(bad, metadata=meta)
        assert exc_info.value.log_id == 5274630918372615


def test_header_parser_supports_dynamic_buckets_and_rfc9110_retry_after() -> None:
    parser = HeaderParser()
    meta = parser.parse(
        429,
        {
            "X-RateLimit-Limit": "300",
            "X-RateLimit-Remaining": "295",
            "X-RateLimit-Reset": "1792007899",
            "X-RateLimit-Write-Limit": "60",
            "X-RateLimit-Write-Remaining": "0",
            "X-RateLimit-Write-Reset": "1792007899",
            "X-RateLimit-Orders-Limit": "60",
            "X-RateLimit-Orders-Remaining": "59",
            "X-RateLimit-Orders-Reset": "1792007899",
            "X-RateLimit-Bulk-Update-Limit": "10",
            "X-RateLimit-Bulk-Update-Remaining": "9",
            "Retry-After": "45",
            "X-Log-Id": "9007199254740991",
            "Idempotent-Replayed": "TRUE",
            "ETag": '"abc"',
            "Vary": "Accept-Language",
        },
    )

    assert meta.log_id == 9007199254740991
    assert meta.idempotent_replayed is True
    assert meta.etag == '"abc"'
    assert meta.vary == "Accept-Language"
    assert meta.retry_after is not None
    assert meta.retry_after.raw == "45"
    assert meta.retry_after.seconds == 45
    assert meta.retry_after.retry_at is None

    assert meta.rate_limit is not None
    assert meta.rate_limit.default is not None
    assert meta.rate_limit.default.limit == 300
    assert meta.rate_limit.write is not None
    assert meta.rate_limit.write.remaining == 0
    assert meta.rate_limit.orders is not None
    assert meta.rate_limit.orders.remaining == 59
    assert meta.rate_limit.buckets["bulk-update"].limit == 10
    assert meta.rate_limit.buckets["bulk-update"].remaining == 9


def test_header_parser_handles_http_date_and_malformed_values() -> None:
    parser = HeaderParser()
    meta = parser.parse(
        503,
        {
            "Retry-After": "Wed, 21 Oct 2026 07:28:00 GMT",
            "X-Log-Id": "not-an-int",
            "X-RateLimit-Limit": "NaN",
            "Idempotent-Replayed": "false",
        },
    )
    assert meta.log_id is None
    assert meta.rate_limit is None
    assert meta.idempotent_replayed is False
    assert meta.retry_after is not None
    assert meta.retry_after.seconds is None
    assert meta.retry_after.retry_at == datetime(2026, 10, 21, 7, 28, 0, tzinfo=UTC)

    bad_retry = parser.parse(503, {"Retry-After": "whenever"})
    assert bad_retry.retry_after is not None
    assert bad_retry.retry_after.raw == "whenever"
    assert bad_retry.retry_after.seconds is None
    assert bad_retry.retry_after.retry_at is None

    zero_log = parser.parse(200, {"X-Log-Id": "0"})
    assert zero_log.log_id is None

    blank_vals = parser.parse(503, {"X-Log-Id": "   ", "Retry-After": "   "})
    assert blank_vals.log_id is None
    assert blank_vals.retry_after is None


def test_error_mapper_replays_all_69_openapi_refusal_examples() -> None:
    mapper = ErrorMapper()
    parser = HeaderParser()
    refusals = _load_openapi_refusals()
    assert len(refusals) == 69

    for status, payload in refusals:
        code = payload["data"]["code"]
        meta = parser.parse(status, {"X-Log-Id": "123"})
        exc = mapper.map_error(status_code=status, payload=payload, metadata=meta)

        expected_cls = CODE_REGISTRY.get(code) or STATUS_REGISTRY.get(
            status, IziMarketAPIError
        )
        assert type(exc) is expected_cls
        assert exc.status_code == status
        assert exc.code == code
        assert exc.log_id == 123

        if code == "storage_unavailable":
            assert type(exc) is IziMarketAPIError
            assert not isinstance(exc, MaintenanceError)
        elif code == "site_maintenance":
            assert isinstance(exc, MaintenanceError)
            assert exc.return_at is not None
        elif code == "public_api_scope_missing":
            assert isinstance(exc, ScopeMissingError)
            assert exc.scope is not None
        elif code == "product_variant_expected":
            assert isinstance(exc, VariantExpectedError)
            assert exc.add_variant is not None
        elif code == "account_blocked":
            assert isinstance(exc, AccountBlockedError)
        elif code in {"account_email_required", "account_email_unverified"}:
            assert isinstance(exc, AccountEmailError)
        elif code == "sales_restricted":
            assert isinstance(exc, SalesRestrictedError)
        elif code in {
            "public_api_idempotency_conflict",
            "message_idempotency_conflict",
        }:
            assert isinstance(exc, IdempotencyConflictError)
        elif code == "public_api_idempotency_in_progress":
            assert isinstance(exc, IdempotencyInProgressError)
        elif code == "stale_version":
            assert isinstance(exc, StaleVersionError)
        elif status == 401:
            assert isinstance(exc, AuthenticationError)
        elif status == 403:
            assert isinstance(exc, ForbiddenError)
        elif status == 404:
            assert isinstance(exc, NotFoundError)
        elif status == 409:
            assert isinstance(exc, ConflictError)
        elif status == 422:
            assert isinstance(exc, APIValidationError)
        elif status == 429:
            assert isinstance(exc, RateLimitError)


def test_error_mapper_handles_unknown_codes_and_non_json_proxy_errors() -> None:
    mapper = ErrorMapper()
    meta = HeaderParser().parse(502, {"X-Log-Id": "7"})

    html_err = mapper.map_error(
        status_code=502,
        payload=None,
        metadata=meta,
        raw_text="<html>Bad Gateway</html>",
    )
    assert type(html_err) is IziMarketAPIError
    assert html_err.code is None
    assert "Bad Gateway" in html_err.message
    assert html_err.log_id == 7

    future_err = mapper.map_error(
        status_code=418,
        payload={
            "status": False,
            "data": {"code": "future_teapot", "message": "brew failed", "extra": True},
        },
        metadata=HeaderParser().parse(418, {}),
    )
    assert type(future_err) is IziMarketAPIError
    assert future_err.code == "future_teapot"
    assert future_err.details == {"extra": True}

    empty_fields_err = mapper.map_error(
        status_code=500,
        payload={"status": False, "data": {"code": "", "message": ""}},
        metadata=HeaderParser().parse(500, {}),
    )
    assert type(empty_fields_err) is IziMarketAPIError
    assert empty_fields_err.code is None
    assert empty_fields_err.message == "HTTP 500"


@pytest.mark.anyio
async def test_make_codecs_end_to_end_sync_and_async() -> None:
    secret = "izp_live_check_secret"

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["authorization"] == f"Bearer {secret}"
        assert request.url.path == f"{API_PREFIX}/me"
        if request.headers.get("x-fail") == "1":
            return httpx.Response(
                503,
                headers={"Retry-After": "120", "X-Log-Id": "55"},
                json={
                    "status": False,
                    "data": {
                        "code": "site_maintenance",
                        "message": "Maintenance",
                        "return_at": "2026-12-27T00:00:00+00:00",
                    },
                },
            )
        return httpx.Response(
            200,
            headers={
                "X-RateLimit-Limit": "300",
                "X-RateLimit-Remaining": "299",
                "X-Log-Id": "54",
            },
            json={"status": True, "data": {"ok": True}},
        )

    codecs = make_codecs(secret)
    with httpx.Client(transport=httpx.MockTransport(handler)) as sync_client:
        sync_transport = SyncTransport(
            base_url=DEFAULT_BASE_URL,
            codecs=codecs,
            http_client=sync_client,
        )
        raw = sync_transport.execute_raw(
            RequestSpec(
                method="GET",
                path="/me",
                api_prefix=API_PREFIX,
                parser=identity_parser,
            )
        )
        assert raw.data == {"ok": True}
        assert raw.metadata.log_id == 54
        assert raw.metadata.rate_limit is not None
        assert raw.metadata.rate_limit.default is not None
        assert raw.metadata.rate_limit.default.remaining == 299

        with pytest.raises(MaintenanceError) as exc_info:
            sync_transport.execute(
                RequestSpec(
                    method="GET",
                    path="/me",
                    api_prefix=API_PREFIX,
                    headers={"x-fail": "1"},
                    parser=identity_parser,
                )
            )
        assert exc_info.value.retry_after is not None
        assert exc_info.value.retry_after.seconds == 120
        assert exc_info.value.return_at == "2026-12-27T00:00:00+00:00"

    async with httpx.AsyncClient(
        transport=httpx.MockTransport(handler)
    ) as async_client:
        async_transport = AsyncTransport(
            base_url=DEFAULT_BASE_URL,
            codecs=codecs,
            http_client=async_client,
        )
        data = await async_transport.execute(
            RequestSpec(
                method="GET",
                path="/me",
                api_prefix=API_PREFIX,
                parser=identity_parser,
            )
        )
        assert data == {"ok": True}
