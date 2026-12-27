# Changelog

This file lists changes for each released version of `izimarket`.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.2] - 2026-12-27

### Added

- Added `Issues` URL to `[project.urls]` in `pyproject.toml`.
- Added light and dark README banners under `docs/assets/`.
- Added contract checks in `tests/contract/test_docs.py` validating executable Python doc snippets and all `48` endpoint signatures in `docs/resources.md`.

### Changed

- Renamed `tests/contract/test_docs_and_examples.py` to `tests/contract/test_docs.py` and updated references in `MAINTENANCE.md`.
- Narrowed `second.data` in the conditional `If-None-Match` / `304` example in `docs/guide.md` for `mypy --strict`.
- Expanded unit tests to reach `100%` statement and branch coverage across `src/izimarket/` and updated the coverage badge in `README.md`.

### Fixed

- Guarded `compute_retry_delay` in `izimarket.retry` against `OverflowError` on large attempt counts using `math.ldexp`.
- Rejected non-finite (`nan`/`inf`) delays in `RetryPolicy`.
- Rejected negative `max_pages` values in `izimarket.pagination` iterators with `ValueError`.
- Rejected empty or whitespace-only `idempotency_key` values in `optional_headers` with `ValueError`.

## [0.1.1] - 2026-12-27

### Changed

- Rewrote `README.md` `Features` and `Usage` sections to focus on SDK capabilities and read the seller key from `IZIMARKET_API_KEY`.
- Restructured user documentation from a single `docs/README.md` into Diátaxis pages (`docs/README.md`, `docs/guide.md`, `docs/resources.md`, `docs/models.md`, `docs/errors.md`, `docs/helpers.md`) with standardized typed method signatures across all `48` operations.
- Replaced ambiguous phrasing across documentation (`README.md`, `CHANGELOG.md`, `docs/`, `MAINTENANCE.md`).
- Expanded PyPI package classifiers in `pyproject.toml`.

### Removed

- Removed `docs/examples/` (12 runnable example scripts) and the corresponding example check from `tests/contract/test_docs_and_examples.py`.
- Removed the first-release artifact check from `MAINTENANCE.md`.

## [0.1.0] - 2026-12-27

### Added

- Synchronous (`IziMarketClient`) and asynchronous (`AsyncIziMarketClient`) clients backed by `httpx`, with context-manager lifecycle and caller-owned `http_client` support.
- Tag-aligned resource namespaces covering all `39` paths and `48` operations across `10` OpenAPI tags (`key`, `account`, `catalog`, `products`, `media`, `stock`, `orders`, `chats`, `analytics`, `webhooks`), with `.raw` wrappers for `ApiResponse[T]` metadata and direct `request()` / `request_raw()` methods.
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
