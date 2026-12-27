# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-12-27

### Added

- Synchronous (`IziMarketClient`) and asynchronous (`AsyncIziMarketClient`) clients backed by `httpx`, with context-manager lifecycle and caller-owned `http_client` support.
- Tag-aligned resource namespaces covering all `39` paths and `48` operations across `10` OpenAPI tags (`key`, `account`, `catalog`, `products`, `media`, `stock`, `orders`, `chats`, `analytics`, `webhooks`), with `.raw` wrappers for `ApiResponse[T]` metadata and `request()` / `request_raw()` escape hatches.
- Hand-written, forward-compatible Pydantic v2 models (`izimarket.models`) covering all `63` OpenAPI schemas, with `extra="allow"` on responses, open enums, and `UnknownVariant` fallback for discriminated unions.
- Typed exception hierarchy rooted at `IziMarketError`, mapping refusal codes and HTTP statuses without shadowing Python builtins or Pydantic's `ValidationError`.
- Response metadata parsing for `X-Log-Id`, `Retry-After`, `Idempotent-Replayed`, `ETag`, `Vary`, and dynamic `X-RateLimit[-<Bucket>]-*` headers.
- Explicit handling for `204 No Content`, conditional `304 Not Modified` (`If-None-Match`), multipart file uploads (`MultipartFile`), and caller-supplied `idempotency_key` parameters.
- Explicit helper modules exposed from the top-level `izimarket` namespace:
  - `izimarket.pagination` — sync/async cursor, numbered, and stateless pagination iterators.
  - `izimarket.retry` — `RetryPolicy`, `call_with_retry`, and `async_call_with_retry`.
  - `izimarket.webhooks` — incoming webhook HMAC-SHA256 signature verification (`verify_signature`, `HmacSignatureVerifier`).
- Secret masking and redaction for `izp_…`, `izs_…`, and `Bearer` tokens in `repr()` and exception messages.
- PEP 561 `py.typed` marker and verified compatibility with Python `3.11`–`3.15`.
- User documentation, 12 runnable examples, and `pytest-cov` configuration.
