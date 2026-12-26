"""Pure request-building and response-handling functions shared by transports."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import date, datetime
from typing import Any, TypeVar
from uuid import UUID

import httpx
from pydantic import BaseModel
from pydantic import ValidationError as PydanticValidationError

from izimarket._http.protocols import ProtocolCodecs
from izimarket._http.request import MultipartFile, RequestSpec, ResponseKind
from izimarket.errors import (
    APIConnectionError,
    APITimeoutError,
    ResponseDecodeError,
    TransportError,
)
from izimarket.types import (
    UNSET,
    ApiResponse,
    ConditionalResponse,
    ResponseMetadata,
    strip_unset,
)

T = TypeVar("T")


def join_url(base_url: str, api_prefix: str, path: str) -> str:
    """Join ``base_url``, optional ``api_prefix``, and ``path`` cleanly.

    Absolute ``http://`` or ``https://`` paths are returned verbatim so callers
    or versioned overrides can target a distinct endpoint URL explicitly.
    """
    if path.startswith(("http://", "https://")):
        return path
    base = base_url.rstrip("/")
    prefix = api_prefix.strip("/")
    rel = path.lstrip("/")
    if prefix:
        return f"{base}/{prefix}/{rel}" if rel else f"{base}/{prefix}"
    return f"{base}/{rel}" if rel else base


def _encode_query_scalar(value: Any) -> str | int | float | bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, datetime | date):
        return value.isoformat()
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, str | int | float):
        return value
    return str(value)


def encode_params(params: Mapping[str, Any] | None) -> dict[str, Any] | None:
    """Drop ``UNSET``/``None`` query parameters and normalize scalar values."""
    if params is None:
        return None
    encoded: dict[str, Any] = {}
    for key, value in params.items():
        if value is UNSET or value is None:
            continue
        if isinstance(value, list | tuple):
            items = [
                _encode_query_scalar(item)
                for item in value
                if item is not UNSET and item is not None
            ]
            if items:
                encoded[key] = items
        else:
            encoded[key] = _encode_query_scalar(value)
    return encoded or None


def encode_json_body(body: Any) -> Any:
    """Serialize Pydantic models and plain mappings with explicit PATCH semantics."""
    if body is UNSET:
        return UNSET
    if isinstance(body, BaseModel):
        # Use explicit kwargs instead of ConfigDict.serialize_by_alias so all
        # pydantic>=2.0 releases behave identically.
        return body.model_dump(mode="json", by_alias=True, exclude_unset=True)
    return strip_unset(body)


def encode_files(
    files: Mapping[str, MultipartFile] | None,
) -> dict[str, tuple[Any, ...]] | None:
    """Convert :class:`MultipartFile` values into ``httpx``'s multipart mapping."""
    if not files:
        return None
    return {field: upload.to_httpx_tuple() for field, upload in files.items()}


def build_request_kwargs(
    spec: RequestSpec[Any],
    *,
    base_url: str,
    codecs: ProtocolCodecs,
    default_headers: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Assemble keyword arguments for ``httpx.Client.request`` / ``AsyncClient``."""
    headers: dict[str, str] = {}
    if default_headers:
        headers.update(default_headers)
    if spec.headers:
        headers.update(spec.headers)
    if codecs.auth is not None:
        codecs.auth.apply(headers)

    kwargs: dict[str, Any] = {
        "method": spec.method.upper(),
        "url": join_url(base_url, spec.api_prefix, spec.path),
        "headers": headers,
        "timeout": httpx.USE_CLIENT_DEFAULT if spec.timeout is UNSET else spec.timeout,
    }

    encoded_params = encode_params(spec.params)
    if encoded_params is not None:
        kwargs["params"] = encoded_params

    encoded_body = encode_json_body(spec.json_body)
    if encoded_body is not UNSET:
        kwargs["json"] = encoded_body

    encoded_files = encode_files(spec.files)
    if encoded_files is not None:
        kwargs["files"] = encoded_files

    return kwargs


def map_transport_error(exc: httpx.HTTPError) -> TransportError:
    """Convert an ``httpx.HTTPError`` into the SDK's transport exception hierarchy."""
    if isinstance(exc, httpx.TimeoutException):
        return APITimeoutError(f"Request timed out: {exc}")
    if isinstance(exc, httpx.NetworkError):
        return APIConnectionError(f"Network error: {exc}")
    return TransportError(f"HTTP transport error: {exc}")


def _decode_json_safe(
    response: httpx.Response,
    *,
    metadata: ResponseMetadata,
    required: bool,
) -> Any:
    if not response.content:
        if required:
            raise ResponseDecodeError(
                "Expected a JSON response body, got empty response.",
                status_code=response.status_code,
                metadata=metadata,
            )
        return None
    try:
        return response.json()
    except ValueError as exc:
        if required:
            raise ResponseDecodeError(
                f"Failed to decode JSON response body: {exc}",
                status_code=response.status_code,
                metadata=metadata,
            ) from exc
        return None


def handle_response(
    spec: RequestSpec[T],
    response: httpx.Response,
    *,
    codecs: ProtocolCodecs,
) -> ApiResponse[T]:
    """Parse an ``httpx.Response`` into :class:`ApiResponse` or raise on error."""
    metadata = codecs.header_parser.parse(response.status_code, response.headers)

    if spec.response_kind is ResponseKind.CONDITIONAL and response.status_code == 304:
        conditional: ConditionalResponse[Any] = ConditionalResponse(
            data=None,
            not_modified=True,
            metadata=metadata,
        )
        return ApiResponse(data=conditional, metadata=metadata)  # type: ignore[arg-type]

    status = response.status_code
    if status >= 400 or status not in spec.expected_statuses:
        payload = _decode_json_safe(response, metadata=metadata, required=False)
        raw_text = response.text if payload is None and response.content else None
        if response.status_code < 400:
            raise ResponseDecodeError(
                f"Unexpected HTTP status {response.status_code}.",
                status_code=response.status_code,
                metadata=metadata,
            )
        raise codecs.error_mapper.map_error(
            status_code=response.status_code,
            payload=payload,
            metadata=metadata,
            raw_text=raw_text,
        )

    if spec.response_kind is ResponseKind.RAW:
        return ApiResponse(data=response.content, metadata=metadata)  # type: ignore[arg-type]

    if spec.response_kind is ResponseKind.EMPTY:
        return ApiResponse(data=None, metadata=metadata)  # type: ignore[arg-type]

    payload = _decode_json_safe(response, metadata=metadata, required=True)
    if codecs.envelope_codec.is_refusal(payload):
        raise codecs.error_mapper.map_error(
            status_code=response.status_code,
            payload=payload,
            metadata=metadata,
        )

    unwrapped = codecs.envelope_codec.unwrap(payload, metadata=metadata)
    try:
        parsed = spec.parser(unwrapped)
    except PydanticValidationError as exc:
        raise ResponseDecodeError(
            f"Response payload failed schema validation: {exc}",
            status_code=response.status_code,
            metadata=metadata,
        ) from exc

    if spec.response_kind is ResponseKind.CONDITIONAL:
        conditional = ConditionalResponse(
            data=parsed,
            not_modified=False,
            metadata=metadata,
        )
        return ApiResponse(data=conditional, metadata=metadata)  # type: ignore[arg-type]

    return ApiResponse(data=parsed, metadata=metadata)
