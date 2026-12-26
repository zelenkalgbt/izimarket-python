# Maintenance & Repository Conventions

Engineering rules, architecture boundaries, style conventions, and release runbook for `izimarket-python` (PyPI package / import name: `izimarket`). `AGENTS.md` is a symlink to this file.

- **Contract source of truth:** [`izimarket-openapi.json`](izimarket-openapi.json) mirrors `https://izi.market/api/v1/public-api/openapi.json?lang=en` verbatim (OpenAPI `3.1.0`, base URL `https://api.izi.market`, prefix `/api/public/v1`, `39` paths, `48` operations, `63` schemas). Never reformat it, so `sha256sum izimarket-openapi.json` stays aligned with the server's HTTP `ETag`. Whenever prose diverges from structured schemas, the JSON spec wins.
- **Document boundaries:**
  - `README.md` and `docs/` are strictly for **library users** (no private modules/helpers, internal registries, linter rules, test names, `izimarket-openapi.json`, or links to `MAINTENANCE.md`).
  - `MAINTENANCE.md` (symlinked as `AGENTS.md`) is for **maintainers, contributors, and AI agents**.

## 1. Identity & Core Principles

- **Distribution & language:** Public MIT-licensed open-source package; English across code, identifiers, docstrings, comments, docs, and commit messages.

### Explicit Over Implicit

Nothing runs silently behind the caller's back:

- **No hidden retries:** Requests execute once unless the caller invokes `izimarket.retry` explicitly.
- **No hidden sleeping or throttling:** Surface `X-RateLimit-*` and `Retry-After` rather than sleeping automatically.
- **No background tasks, threads, or global mutable state:** Keep client state scoped to each client instance.
- **No implicit caching:** Do not cache API responses inside the client.
- **No silent `Idempotency-Key` generation:** Accept `idempotency_key` explicitly on `x-idempotent: true` operations; never invent keys.
- **No silent `Accept-Language` injection:** Send `Accept-Language` only when configured explicitly by the caller.
- **Explicit conveniences only:** Pagination iterators, retry helpers, and webhook verification live in separate modules (exposed via `izimarket.pagination`, `izimarket.retry`, and `izimarket.webhooks`) and run only when called explicitly.

## 2. Tooling & Dependencies

- Pure Python (`py.typed`), managed with `uv` (committed `uv.lock`) and built via `uv_build` (`src/izimarket/` layout).
- Keep runtime dependencies minimal. Python floor, dependency lists/bounds, linter rules, and `mypy` settings live in [`pyproject.toml`](pyproject.toml).

## 3. Architecture & Layer Boundaries

```text
src/izimarket/
├── __init__.py       # Public facade (clients, errors, types, models, helpers) and __version__
├── _secrets.py       # Secret masking and header redaction (zero internal imports)
├── types.py          # Response, metadata, rate-limit, and UNSET types
├── errors.py         # Exception hierarchy rooted at IziMarketError
├── pagination.py     # Explicit sync/async pagination iterators
├── retry.py          # Explicit RetryPolicy and sync/async retry helpers
├── webhooks/         # Incoming webhook HMAC-SHA256 verifier
├── _http/            # API-agnostic RequestSpec[T] pipeline and transports
├── _protocol/        # Auth, constants, envelope, header parser, error mapper/registries
├── models/           # Pydantic v2 contract models
├── _endpoints/       # Pure RequestSpec[T] builders (one per endpoint)
├── resources/        # Thin sync, async, and .raw wrappers (10 OpenAPI tags)
└── client.py         # IziMarketClient and AsyncIziMarketClient
```

Enforced by `tests/architecture/`:

- `test_layer_imports.py` — one-way import DAG across layers.
- `test_sync_async_parity.py` — signature parity across sync, async, and `.raw` methods.
- `test_no_secret_leaks.py` — `MaskedSecret`, `redact_secrets`, `redact_headers`, and exception/repr checks.

## 4. Design & Contract Rules

### Client & Endpoint Design

- **Hand-written SDK:** Write endpoints and Pydantic models manually against `izimarket-openapi.json` (no codegen).
- **Tag-aligned namespaces:** Mirror the 10 OpenAPI tags (`client.products.get(...)`) without duplicate flat aliases on the client.
- **Single endpoint definition:** Define each operation once as a pure `RequestSpec[T]` builder in `_endpoints/`, shared across sync, async, and `.raw` wrappers.
- **Lifecycle & caller-owned clients:** Support `with` / `async with` and `.close()` / `.aclose()`. Never mutate or close caller-supplied `httpx.Client` / `httpx.AsyncClient` instances (preserve their timeout via `httpx.USE_CLIENT_DEFAULT`).
- **Explicit metadata & escape hatches:** Expose `client.<resource>.raw.<method>(...)` returning `ApiResponse[T]`, `ConditionalResponse[T]` for `304`, and `client.request(...)` / `client.request_raw(...)`. Never add hidden `last_response` state or `@overload raw=True`.
- **Timeout parameter naming:** Name the per-request timeout override `request_timeout` (not `timeout`) on `request()` / `request_raw()` to satisfy `ruff` rule `ASYNC109` consistently across sync and async clients.
- **Idempotency & uploads:** Accept explicit `idempotency_key` on `x-idempotent: true` endpoints (required on `products.bulk_create`, enforced with `422 validation_failed`). Send `multipart/form-data` with field `file` on upload endpoints.
- **Auth & defaults:** Send `Authorization: Bearer <api_key>` (`izp_…`). Default `base_url` to `https://api.izi.market` and keep timeouts explicit (`30.0` seconds).

### Models & Wire Format

- **Naming:** PascalCase Pydantic v2 models matching OpenAPI component names where practical.
- **Forward compatibility:** Configure `ResponseModel` with `extra="allow"`, `frozen=True`, and `populate_by_name=True` (unexpected keys remain in `.model_extra`). Use `make_open_enum_validator` for response enums, `Enum | str` for request enums/query args, and `make_fallback_discriminator` → `UnknownVariant` for response discriminated unions.
- **Request models:** Configure `RequestModel` with `extra="forbid"`. Serialize via `model_dump(mode="json", by_alias=True, exclude_unset=True)` in `_http/pipeline.py` (instead of `ConfigDict.serialize_by_alias`) so behavior stays identical across all `pydantic>=2.0` releases.
- **Envelopes & empty/conditional responses:** Unwrap `{"data": ..., "status": true}` into typed models. Return `None` for `204 No Content` (`ResponseKind.EMPTY`) and `ConditionalResponse[T]` for `304 Not Modified` (`ResponseKind.CONDITIONAL`).
- **Money & numbers:** Store money as integer minor units (`amount_minor: int`, `currency: str`), never `float` and never `Literal["RUB"]`. Match OpenAPI `number` fields; on `Cs2LotInput.float`, annotate as `str | builtins.float | None` to avoid shadowing builtin `float` under `from __future__ import annotations`.
- **Dates & IDs:** Use `datetime` for `format: date-time`, `date` for `format: date`, `UUID` for `format: uuid`, `int` for integer IDs, and `str` for non-UUID string IDs.
- **Pagination:** Expose raw `page` / `cursor` parameters on list methods; keep convenience iterators in `izimarket.pagination` (using stateless helpers for pages without `current_page`).

### Errors, Metadata & Secrets

- **Exception hierarchy:** Root all exceptions at `IziMarketError`. Wrap `httpx.HTTPError` in `TransportError` (`APITimeoutError`, `APIConnectionError`) via `raise ... from exc` so `httpx` does not leak into the public exception hierarchy.
- **Error mapping:** Parse `{"data": {"message", "code", ...}, "status": false}` via `ErrorMapper` (`CODE_REGISTRY` first, then `STATUS_REGISTRY`, then `IziMarketAPIError`). Keep HTTP `503` out of `STATUS_REGISTRY` so only `site_maintenance` maps to `MaintenanceError` (`storage_unavailable` falls back to `IziMarketAPIError`).
- **Shadowing:** Avoid shadowing Python builtins (`PermissionError`, `TimeoutError`, `ConnectionError`) and Pydantic's `ValidationError` (use `APIValidationError`).
- **Metadata:** Parse `X-Log-Id`, `Retry-After` (raw + integer seconds or UTC HTTP-date), `Idempotent-Replayed`, `ETag`, `Vary`, and dynamic `X-RateLimit[-<Bucket>]-*` headers into optional fields on `ResponseMetadata` (do not hardcode fixed bucket sets or assume `429`/`503` headers are always present).
- **Secrets:** Keep `MaskedSecret`, `redact_secrets`, and `redact_headers` in `src/izimarket/_secrets.py`. Never emit `izp_…`, `izs_…`, or `Authorization` values in `repr()`, logs, or exception messages. `redact_headers` is a private helper exercised by tests; `ResponseMetadata.headers` retains raw server response headers.

## 5. Code Style & Typing

- Follow `ruff` and strict `mypy` settings in [`pyproject.toml`](pyproject.toml); annotate all public functions, methods, parameters, and return values.
- Use Python 3.11+ syntax (`X | Y`, `list[...]`, `dict[...]`, `StrEnum`, `Self`, `datetime.UTC`).
- Write Google-style English docstrings on public classes, methods, and functions.
- Naming: `snake_case` (modules, functions, methods, variables, fields), `PascalCase` (classes, models, exceptions), `UPPER_CASE` (constants).

## 6. Testing & Verification

- Use `pytest` with `httpx.MockTransport` (offline only, no real keys or network calls).
- Contract tests cover OpenAPI paths/operations (`tests/contract/test_openapi_coverage.py`), refusal examples (`tests/contract/test_openapi_examples.py`), and docs/links/examples/version sync (`tests/contract/test_docs_and_examples.py`).
- Test sync, async, and `.raw` paths for auth headers, request serialization, envelope unwrapping, `204`/`304`, typed error parsing, response metadata headers, `Idempotency-Key`, and multipart uploads.
- The coverage badge in `README.md` (`img.shields.io/badge/coverage-<N>%25-...`) is static; update it whenever the `TOTAL` percentage reported by `uv run pytest --cov` changes.

Canonical verification suite:

```bash
uv lock --check
uv run ruff check .
uv run ruff format --check .
uv run mypy .
uv run mypy --strict scripts/diff_openapi.py
uv run mypy --strict docs/examples
uv run pytest --cov
rm -rf dist && uv build
```

## 7. OpenAPI Update Workflow

1. **Detect changes:** Compare remote HTTP `ETag` (or downloaded body SHA-256) against `sha256sum izimarket-openapi.json`; do not rely on `info.version`. If hashes differ, download the spec to a temp file and classify it (stop on `NO_CHANGE`):
   ```bash
   uv run python scripts/diff_openapi.py --old izimarket-openapi.json --new /path/to/new-openapi.json
   ```
2. **Stage the spec:** Overwrite `izimarket-openapi.json` with the exact downloaded bytes and commit it alone (`chore: update openapi spec`).
3. **Audit diffs:** Review `scripts/diff_openapi.py` output and, when needed, diff sorted JSON (`jq -S .` or `python3 -m json.tool --sort-keys`) against `HEAD~1:izimarket-openapi.json` across `openapi`, `servers`, `info.description`, `security`, `components.securitySchemes`, `tags`, `paths`, `components.parameters`, `components.headers`, `components.requestBodies`, `components.responses`, `components.schemas`, `components.examples`, and `webhooks`.
4. **Apply changes** per the matrix below. For new or changed operations, wire `idempotency_key` (`x-idempotent: true`), `files={"file": file}` (`multipart/form-data`), `ResponseKind.EMPTY` + `frozenset({204})`, `ResponseKind.CONDITIONAL` (`304`), exact `expected_statuses` (`201`/`202`), and all 4 resource wrappers (`<Tag>Resource`, `Raw<Tag>Resource`, `Async<Tag>Resource`, `AsyncRaw<Tag>Resource`). Verify spec contradictions against the live API before changing public method signatures.
5. **Update counts & docs:** Refresh path/operation/schema counts in this file and `docs/README.md` (plus affected sections of `docs/README.md` if operations, models, or tags changed).
6. **Verify:** Run the canonical verification suite from [Section 6](#6-testing--verification).

### Change-Type Matrix

| Change Type | Files to Touch | Caller Impact |
| --- | --- | --- |
| Prose / examples only | Check `info.description` for contract rule changes; update docstrings/docs if useful | None |
| Global contract (`servers`, `security`, envelope, headers, `openapi` version) | `src/izimarket/_protocol/`, `_http/` if transport rules change, contract tests, `MAINTENANCE.md` | Varies |
| New response field / enum value / union branch | `src/izimarket/models/<domain>.py` (runtime survives via `extra="allow"`, open enums, `UnknownVariant`) | Additive |
| Field renamed or nested deeper | `validation_alias=AliasPath(...)` or `alias=...` in `src/izimarket/models/<domain>.py` | None if public name kept |
| New `X-RateLimit-<Bucket>-*` window | None (parsed dynamically into `RateLimitState.buckets`) | None |
| New `data.code` refusal | Optional subclass in `src/izimarket/errors.py` + `CODE_REGISTRY` entry in `_protocol/errors.py` | None (`IziMarketAPIError` fallback) |
| Changed HTTP method, path, or `201`/`202` | `src/izimarket/_endpoints/<domain>.py` (sync, async, and `.raw` update together) | Usually none |
| Additive operation (existing tag) | `models/` (incl. `models/__init__.py`), `_endpoints/`, `resources/`, `OPERATION_REGISTRY`, `tests/resources/test_<tag>.py`, `docs/` | Additive |
| New API tag / domain | New `models/`, `_endpoints/`, `resources/`, `tests/resources/` + wire in `client.py` & `resources/__init__.py` + `OPERATION_REGISTRY`, `docs/` | Additive |
| Removed / renamed operation, `200` ↔ `204`, new required param, or narrowed constraint | `_endpoints/`, `resources/`, `OPERATION_REGISTRY`, tests, `docs/` | Breaking |
| Deprecated operation | Deprecation notes in docstrings and `docs/README.md` | None |
| Incoming webhook signing scheme changed | `src/izimarket/webhooks/`, `tests/unit/test_webhook_verify.py`, `docs/README.md` | Varies |

## 8. Git, Versioning & Releases

- **Commits:** Conventional Commits (`feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `chore:`) in English.
- **Secrets:** Never commit `.env` files, API keys, or webhook signing secrets.

### SemVer Rules (highest severity wins)

- Breaking public SDK change → `MAJOR` (`MINOR` while on `0.x.y`).
- New endpoint, model, optional field, metadata field, helper, or exception subclass → `MINOR`.
- Bug fix matching the existing spec → `PATCH`.
- OpenAPI prose/formatting or docs-only edits → no bump or tag required.

### Tagging Checklist

1. Ensure the working tree is clean on `main` and synced with `origin/main`.
2. Bump the version in **both** places (verified by `tests/contract/test_docs_and_examples.py`) and update `CHANGELOG.md`:
   - `pyproject.toml`: `uv version --bump patch` (or `minor`, `major`, or explicit `X.Y.Z`).
   - `src/izimarket/__init__.py`: `__version__ = "X.Y.Z"`.
3. Run the canonical verification suite from [Section 6](#6-testing--verification) and update the static coverage badge in `README.md` if the `TOTAL` percentage changed.
4. Commit the version bump (and `README.md` if the coverage badge changed) with release notes (added, changed, fixed, breaking) in the commit body, attach an annotated tag, and push:
   ```bash
   git add pyproject.toml uv.lock src/izimarket/__init__.py CHANGELOG.md
   git commit -m "chore(release): vX.Y.Z" -m "<release notes>"
   git tag -a vX.Y.Z -m "Release vX.Y.Z"
   git push origin main --follow-tags
   ```

### Tag Hygiene & Bad Uploads

- Never move, delete, or force-push a tag after publishing or announcing it.
- If a broken release reaches PyPI, yank it in the PyPI project UI and ship the fix as `X.Y.(Z+1)` with a new tag.

## 9. Publishing to PyPI

1. **Artifact check (first release only):** Verify built artifacts contain only `izimarket/` modules, `LICENSE`, `README.md`, `py.typed`, and `dist-info/` metadata (no `.env`, `tests/`, `scripts/`, or `izimarket-openapi.json`):
   ```bash
   python3 -m zipfile -l dist/izimarket-X.Y.Z-py3-none-any.whl
   tar -tzf dist/izimarket-X.Y.Z.tar.gz
   ```
2. **Upload with `uv publish`:** Pass tokens via `UV_PUBLISH_TOKEN` (never as CLI flags or committed files) and unset it afterward. Add `--publish-url https://test.pypi.org/legacy/ --check-url https://test.pypi.org/simple/` for an optional TestPyPI dry run/upload.
   ```bash
   export UV_PUBLISH_TOKEN="pypi-..."
   uv publish --check-url https://pypi.org/simple/ --dry-run
   uv publish --check-url https://pypi.org/simple/
   ```
3. **Post-publish smoke check:**
   ```bash
   uv run --no-project --with izimarket==X.Y.Z python -c "import izimarket; print(izimarket.__version__)"
   ```
