"""Unit tests for the shared HTTP pipeline, SyncTransport, and AsyncTransport."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

import httpx
import pytest
from pydantic import BaseModel, ConfigDict, Field

from izimarket._endpoints import optional_headers
from izimarket._http.pipeline import (
    build_request_kwargs,
    encode_json_body,
    encode_params,
    join_url,
)
from izimarket._http.protocols import ProtocolCodecs
from izimarket._http.request import (
    MultipartFile,
    RequestSpec,
    ResponseKind,
    identity_parser,
)
from izimarket._http.transport import AsyncTransport, SyncTransport
from izimarket._protocol import EnvelopeCodec, ErrorMapper, HeaderParser
from izimarket.errors import (
    APIConnectionError,
    APITimeoutError,
    IziMarketAPIError,
    IziMarketError,
    ResponseDecodeError,
    TransportError,
)
from izimarket.types import UNSET, ConditionalResponse, strip_unset


class SamplePatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = None
    price_minor: int = Field(alias="priceMinor")
    when: datetime | None = None


class SampleResponse(BaseModel):
    model_config = ConfigDict(extra="allow", frozen=True)

    id: UUID
    name: str


def test_join_url_handles_slashes_and_absolute_urls() -> None:
    assert (
        join_url("https://api.izi.market/", "/api/public/v1/", "/products")
        == "https://api.izi.market/api/public/v1/products"
    )
    assert (
        join_url("https://api.izi.market", "", "/api/public/v1/orders")
        == "https://api.izi.market/api/public/v1/orders"
    )
    assert (
        join_url("https://api.izi.market", "/api/public/v1", "https://other.test/x")
        == "https://other.test/x"
    )


def test_encode_params_drops_unset_and_none_and_formats_scalars() -> None:
    uid = UUID("0e330f41-c01d-47f0-b54f-d71e69c35111")
    dt = datetime(2026, 12, 26, 10, 0, tzinfo=UTC)
    assert encode_params(
        {
            "skip_unset": UNSET,
            "skip_none": None,
            "product_id": uid,
            "since": dt,
            "unread_only": True,
            "tags": ["a", None, UNSET, "b"],
        }
    ) == {
        "product_id": str(uid),
        "since": dt.isoformat(),
        "unread_only": True,
        "tags": ["a", "b"],
    }
    assert encode_params({"a": None, "b": UNSET, "empty_seq": [None, UNSET]}) is None
    assert encode_params({"amount": Decimal("1.50")}) == {"amount": "1.50"}


def test_unset_repr_and_strip_unset_sequences() -> None:
    assert repr(UNSET) == "UNSET"
    assert strip_unset(["a", UNSET, {"k": UNSET, "v": 1}]) == ["a", {"v": 1}]
    assert strip_unset(("a", UNSET, None)) == ("a", None)


def test_optional_headers_rejects_blank_idempotency_key() -> None:
    with pytest.raises(ValueError, match="idempotency_key"):
        optional_headers(idempotency_key="   ")
    assert optional_headers(idempotency_key="valid-key-1") == {
        "Idempotency-Key": "valid-key-1"
    }


def test_build_request_kwargs_without_auth() -> None:
    codecs = ProtocolCodecs(
        auth=None,
        envelope_codec=EnvelopeCodec(),
        header_parser=HeaderParser(),
        error_mapper=ErrorMapper(),
    )
    spec = RequestSpec(method="get", path="/ping", parser=identity_parser)
    kwargs = build_request_kwargs(
        spec,
        base_url="https://api.izi.market",
        codecs=codecs,
    )
    assert kwargs["headers"] == {}
    assert kwargs["method"] == "GET"


def test_encode_json_body_preserves_null_and_drops_unset() -> None:
    patch = SamplePatch(priceMinor=500, title=None)
    assert encode_json_body(patch) == {"priceMinor": 500, "title": None}

    raw = {"a": 1, "b": None, "c": UNSET, "nested": {"x": UNSET, "y": None}}
    assert encode_json_body(raw) == {"a": 1, "b": None, "nested": {"y": None}}


def test_sync_transport_executes_json_empty_conditional_multipart_and_raw(
    stub_codecs: ProtocolCodecs,
) -> None:
    seen: list[httpx.Request] = []
    uid = "0e330f41-c01d-47f0-b54f-d71e69c35111"

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if request.method == "GET" and request.url.path == "/api/public/v1/items/1":
            return httpx.Response(
                200,
                headers={"X-Log-Id": "77", "Idempotent-Replayed": "true"},
                json={"status": True, "data": {"id": uid, "name": "ok", "extra": 42}},
            )
        if request.method == "DELETE":
            return httpx.Response(204, headers={"X-Log-Id": "78"})
        if request.method == "GET" and request.url.path == "/api/public/v1/schema":
            if request.headers.get("If-None-Match") == '"v1"':
                return httpx.Response(304, headers={"ETag": '"v1"'})
            return httpx.Response(
                200,
                headers={"ETag": '"v1"', "Vary": "Accept-Language"},
                json={"status": True, "data": {"version": 1}},
            )
        if request.method == "POST" and request.url.path == "/api/public/v1/media":
            assert "multipart/form-data" in request.headers["content-type"]
            assert b'name="file"' in request.content
            return httpx.Response(201, json={"status": True, "data": {"id": "up-1"}})
        if request.method == "GET" and request.url.path == "/api/public/v1/raw":
            return httpx.Response(200, content=b"plain-bytes")
        raise AssertionError(f"Unexpected request: {request.method} {request.url}")

    external = httpx.Client(transport=httpx.MockTransport(handler))
    external_headers_before = dict(external.headers)
    transport = SyncTransport(
        base_url="https://api.izi.market",
        codecs=stub_codecs,
        http_client=external,
    )

    try:
        raw_item = transport.execute_raw(
            RequestSpec(
                method="GET",
                path="/items/1",
                api_prefix="/api/public/v1",
                parser=SampleResponse.model_validate,
            )
        )
        assert raw_item.data.id == UUID(uid)
        assert raw_item.data.model_extra == {"extra": 42}
        assert raw_item.metadata.log_id == 77
        assert raw_item.metadata.idempotent_replayed is True

        empty = transport.execute(
            RequestSpec(
                method="DELETE",
                path="/items/1",
                api_prefix="/api/public/v1",
                parser=lambda _: None,
                expected_statuses=frozenset({204}),
                response_kind=ResponseKind.EMPTY,
            )
        )
        assert empty is None

        modified: ConditionalResponse[dict[str, Any]] = transport.execute(
            RequestSpec(
                method="GET",
                path="/schema",
                api_prefix="/api/public/v1",
                parser=identity_parser,
                expected_statuses=frozenset({200}),
                response_kind=ResponseKind.CONDITIONAL,
            )
        )
        assert modified.not_modified is False
        assert modified.data == {"version": 1}
        assert modified.etag == '"v1"'
        assert modified.vary == "Accept-Language"

        not_modified: ConditionalResponse[dict[str, Any]] = transport.execute(
            RequestSpec(
                method="GET",
                path="/schema",
                api_prefix="/api/public/v1",
                headers={"If-None-Match": '"v1"'},
                parser=identity_parser,
                expected_statuses=frozenset({200}),
                response_kind=ResponseKind.CONDITIONAL,
            )
        )
        assert not_modified.not_modified is True
        assert not_modified.data is None
        assert not_modified.etag == '"v1"'

        uploaded = transport.execute(
            RequestSpec(
                method="POST",
                path="/media",
                api_prefix="/api/public/v1",
                files={"file": MultipartFile("a.png", b"png-bytes", "image/png")},
                parser=identity_parser,
                expected_statuses=frozenset({201}),
            )
        )
        assert uploaded == {"id": "up-1"}

        raw_bytes = transport.execute(
            RequestSpec(
                method="GET",
                path="/raw",
                api_prefix="/api/public/v1",
                parser=identity_parser,
                response_kind=ResponseKind.RAW,
            )
        )
        assert raw_bytes == b"plain-bytes"

        # Accept-Language must never be injected silently.
        assert all("accept-language" not in req.headers for req in seen)
        assert all(
            req.headers["authorization"] == "Bearer izp_test_token_123456"
            for req in seen
        )
    finally:
        transport.close()

    # Caller-owned httpx.Client must stay open and unmutated.
    assert external.is_closed is False
    assert dict(external.headers) == external_headers_before
    external.close()


def test_sync_transport_maps_errors_and_wraps_httpx_failures(
    stub_codecs: ProtocolCodecs,
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/public/v1/refusal":
            return httpx.Response(
                422,
                headers={"X-Log-Id": "99"},
                json={
                    "status": False,
                    "data": {"code": "validation_failed", "message": "bad", "x": 1},
                },
            )
        if request.url.path == "/api/public/v1/bad-schema":
            return httpx.Response(
                200,
                headers={"X-Log-Id": "100"},
                json={"status": True, "data": {"id": "not-a-uuid", "name": "oops"}},
            )
        if request.url.path == "/api/public/v1/bad-json":
            return httpx.Response(200, content=b"{invalid")
        if request.url.path == "/api/public/v1/empty-json":
            return httpx.Response(200, content=b"")
        if request.url.path == "/api/public/v1/refusal-200":
            return httpx.Response(
                200,
                json={
                    "status": False,
                    "data": {"code": "soft_refusal", "message": "denied"},
                },
            )
        if request.url.path == "/api/public/v1/bad-gateway":
            return httpx.Response(502, content=b"<html>Bad Gateway</html>")
        if request.url.path == "/api/public/v1/empty-error":
            return httpx.Response(502, content=b"")
        if request.url.path == "/api/public/v1/timeout":
            raise httpx.ReadTimeout("timed out")
        if request.url.path == "/api/public/v1/network":
            raise httpx.ConnectError("connection dropped")
        if request.url.path == "/api/public/v1/proto":
            raise httpx.UnsupportedProtocol("bad scheme")
        return httpx.Response(201, json={"status": True, "data": {}})

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        transport = SyncTransport(
            base_url="https://api.izi.market",
            codecs=stub_codecs,
            http_client=client,
        )

        with pytest.raises(IziMarketAPIError) as exc_info:
            transport.execute(
                RequestSpec(
                    method="GET",
                    path="/refusal",
                    api_prefix="/api/public/v1",
                    parser=identity_parser,
                )
            )
        assert exc_info.value.status_code == 422
        assert exc_info.value.code == "validation_failed"
        assert exc_info.value.details == {"x": 1}
        assert exc_info.value.log_id == 99

        with pytest.raises(ResponseDecodeError) as dec_info:
            transport.execute(
                RequestSpec(
                    method="GET",
                    path="/bad-schema",
                    api_prefix="/api/public/v1",
                    parser=SampleResponse.model_validate,
                )
            )
        assert dec_info.value.log_id == 100

        with pytest.raises(ResponseDecodeError):
            transport.execute(
                RequestSpec(
                    method="GET",
                    path="/bad-json",
                    api_prefix="/api/public/v1",
                    parser=identity_parser,
                )
            )

        with pytest.raises(ResponseDecodeError, match="empty response"):
            transport.execute(
                RequestSpec(
                    method="GET",
                    path="/empty-json",
                    api_prefix="/api/public/v1",
                    parser=identity_parser,
                )
            )

        with pytest.raises(IziMarketAPIError) as refusal_200_info:
            transport.execute(
                RequestSpec(
                    method="GET",
                    path="/refusal-200",
                    api_prefix="/api/public/v1",
                    parser=identity_parser,
                )
            )
        assert refusal_200_info.value.code == "soft_refusal"

        with pytest.raises(IziMarketAPIError) as gw_info:
            transport.execute(
                RequestSpec(
                    method="GET",
                    path="/bad-gateway",
                    api_prefix="/api/public/v1",
                    parser=identity_parser,
                )
            )
        assert gw_info.value.status_code == 502
        assert "Bad Gateway" in gw_info.value.message

        with pytest.raises(IziMarketAPIError) as empty_err_info:
            transport.execute(
                RequestSpec(
                    method="GET",
                    path="/empty-error",
                    api_prefix="/api/public/v1",
                    parser=identity_parser,
                )
            )
        assert empty_err_info.value.status_code == 502
        assert empty_err_info.value.message == "HTTP 502"

        with pytest.raises(ValueError, match=r"ResponseKind\.CONDITIONAL"):
            transport.execute_conditional(
                RequestSpec(
                    method="GET",
                    path="/wrong-kind",
                    api_prefix="/api/public/v1",
                    parser=identity_parser,
                )
            )

        with pytest.raises(ResponseDecodeError):
            transport.execute(
                RequestSpec(
                    method="GET",
                    path="/wrong-status",
                    api_prefix="/api/public/v1",
                    parser=identity_parser,
                )
            )

        with pytest.raises(APITimeoutError) as to_info:
            transport.execute(
                RequestSpec(
                    method="GET",
                    path="/timeout",
                    api_prefix="/api/public/v1",
                    parser=identity_parser,
                )
            )
        assert isinstance(to_info.value, IziMarketError)
        assert isinstance(to_info.value.__cause__, httpx.ReadTimeout)

        with pytest.raises(APIConnectionError) as net_info:
            transport.execute(
                RequestSpec(
                    method="GET",
                    path="/network",
                    api_prefix="/api/public/v1",
                    parser=identity_parser,
                )
            )
        assert isinstance(net_info.value.__cause__, httpx.ConnectError)

        with pytest.raises(TransportError) as proto_info:
            transport.execute(
                RequestSpec(
                    method="GET",
                    path="/proto",
                    api_prefix="/api/public/v1",
                    parser=identity_parser,
                )
            )
        assert isinstance(proto_info.value.__cause__, httpx.UnsupportedProtocol)


@pytest.mark.anyio
async def test_async_transport_parity_and_non_closure(
    stub_codecs: ProtocolCodecs,
) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/public/v1/echo":
            body = json.loads(request.content.decode("utf-8"))
            return httpx.Response(200, json={"status": True, "data": body})
        raise httpx.ReadTimeout("async timeout")

    external = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    transport = AsyncTransport(
        base_url="https://api.izi.market",
        codecs=stub_codecs,
        http_client=external,
    )
    try:
        resp = await transport.execute_raw(
            RequestSpec(
                method="PATCH",
                path="/echo",
                api_prefix="/api/public/v1",
                json_body=SamplePatch(priceMinor=250, title=None),
                parser=identity_parser,
            )
        )
        assert resp.data == {"priceMinor": 250, "title": None}

        with pytest.raises(APITimeoutError) as exc_info:
            await transport.execute(
                RequestSpec(
                    method="GET",
                    path="/timeout",
                    api_prefix="/api/public/v1",
                    parser=identity_parser,
                )
            )
        assert isinstance(exc_info.value.__cause__, httpx.ReadTimeout)

        with pytest.raises(ValueError, match=r"ResponseKind\.CONDITIONAL"):
            await transport.execute_conditional(
                RequestSpec(
                    method="GET",
                    path="/wrong-kind",
                    api_prefix="/api/public/v1",
                    parser=identity_parser,
                )
            )
    finally:
        await transport.aclose()

    assert external.is_closed is False
    await external.aclose()

    owned = AsyncTransport(base_url="https://api.izi.market", codecs=stub_codecs)
    await owned.aclose()
