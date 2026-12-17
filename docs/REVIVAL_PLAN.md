# Revival Plan

**Project:** `public-infra-system-danang`  
**Status:** Planned  
**Objective:** Restore reliable backend execution, deterministic analytics, portable unit tests, and a consistent civic GIS interface without changing established public contracts.

## 1. Compatibility rules

- Retain Python 3.12+, FastAPI, SQLAlchemy async, PostgreSQL/PostGIS, and Celery.
- Retain Next.js 16, React 19, TypeScript, Tailwind CSS, MapLibre GL, and Radix UI.
- Preserve existing function signatures, exports, response schemas, task names, and configuration keys unless a documented migration requires otherwise.
- Keep production integrations real. Test portability must not silently disable authentication, persistence, logging, or task delivery in production.
- Do not introduce placeholder analytics, randomized fallback results, or fabricated operational data.

## 2. Implementation phases

### P0 — Authentication migration

**Files:** `backend/pyproject.toml`, `backend/app/core/security.py`

- Replace `python-jose[cryptography]>=3.3.0` with `PyJWT[crypto]>=2.10.1,<3.0` after checking remaining imports.
- Import `jwt` from PyJWT and migrate exception handling to `jwt.exceptions`.
- Preserve existing token creation and verification helpers, configured signing keys, algorithms, lifetimes, and claims.
- Pass an explicit trusted algorithm allowlist to `jwt.decode`; never derive it from an unverified token header.
- Use timezone-aware UTC expiration values. Encode `sub` as a string and preserve the application-level identity contract.
- Validate required claims and token purpose according to the existing authentication policy. Preserve expected HTTP error responses.
- Assess previously issued token compatibility before deployment; document any required reauthentication.

**Acceptance:** Valid tokens round-trip. Expired, malformed, incorrectly signed, wrong-purpose, and disallowed-algorithm tokens are rejected.

### P0 — Portable unit-test dependencies

**Scope:** Modules importing `structlog` or `celery` and backend test fixtures.

- Retain both production dependencies in `backend/pyproject.toml`.
- Provide narrowly scoped, stdlib-only test shims where isolated unit tests cannot install these integrations.
- Adapt structured logging to `logging.getLogger`, accepting event names and structured keyword fields without leaking sensitive values.
- Provide the minimal Celery decorator and callable behavior required by tested modules, preserving wrapped function metadata with `functools.wraps`.
- Support direct synchronous task execution in isolated tests only. Do not pretend that broker delivery, retries, or scheduling succeeded.
- Activate shims explicitly through test fixtures or a dedicated test-only import path. Restore patched modules after each test scope.
- Never catch unrelated import failures or silently substitute shims during production startup.

**Acceptance:** Pure unit tests run without a broker or logging service. Integration tests exercise installed dependencies and real task registration.

### P1 — Daily KPI computation

**File:** `tasks_kpi.py` in the existing backend task package.

- Replace placeholder behavior in `compute_daily_kpi_summary` with real database-backed aggregation.
- Preserve the existing callable signature, Celery task registration, and result schema.
- Derive reporting boundaries from the configured business timezone, using `Asia/Ho_Chi_Minh` for Đà Nẵng civic reporting unless existing configuration specifies otherwise.
- Convert boundaries to aware UTC timestamps and query a half-open interval `[start, end)`.
- Compute documented KPI counts, durations, and rates from authoritative records. Define denominators, exclusions, and missing-data behavior explicitly.
- Handle empty datasets and zero denominators without inventing successful outcomes.
- Use transactional writes and an idempotent reporting-date key where summaries are persisted. Roll back failed writes and propagate actionable errors.
- Avoid per-record queries; verify aggregation queries against representative PostgreSQL data.

**Acceptance:** Fixture-derived totals match independently calculated values. Repeated execution does not duplicate summaries. Adjacent reporting days do not overlap.

### P1 — Asset risk and UTC consistency

**File:** `analytics/router.py` in the existing backend analytics package.

- Extract or implement `compute_asset_risk_score` as a pure, independently importable function.
- Preserve the established risk model, numeric return contract, thresholds, and documented score bounds.
- Pass all required inputs explicitly, including the reference time when age affects scoring. Do not access the database, network, random state, or system clock inside the scorer.
- Define behavior for missing values, invalid ranges, and future timestamps. Avoid implicit mutation of input records.
- Keep query execution, authorization, serialization, and HTTP handling in the router.
- Replace naive UTC construction with `datetime.now(UTC)` using `datetime.UTC` or its imported equivalent.
- Normalize aware timestamps with `astimezone(UTC)`. Interpret naive timestamps only when their source timezone is known; otherwise reject them at the boundary.

**Acceptance:** Identical inputs produce identical scores. Equivalent timezone representations yield equivalent results. No naive/aware datetime comparisons remain.

### P1 — Deterministic classifier fallback

**File:** `ai-service/app/classifier.py`

- Replace process-dependent `hash()` fallback behavior with `hashlib.sha256` over consistently normalized UTF-8 input.
- Convert digest bytes to an unsigned integer and map it deterministically to a stable, explicitly ordered label collection.
- Preserve classifier response types and existing inference behavior when the primary model is available.
- Handle empty input and unavailable labels explicitly. Distinguish fallback output from model inference through existing metadata or structured logs.
- Never present hash-derived output as measured model confidence or use it as an authoritative safety decision.

**Acceptance:** Identical normalized inputs produce the same fallback result across processes, restarts, and `PYTHONHASHSEED` values.

### P2 — Design governance

**Files:** `DESIGN.md`, `tokens.json`

- Establish Civic GIS Slate/Blue as the shared visual system.
- Treat `DESIGN.md` as the normative usage specification and `tokens.json` as the canonical machine-readable token registry.
- Bind semantic tokens to frontend CSS variables and Tailwind utilities. Reuse them in MapLibre styles, Recharts, and Radix-based components.
- Implement both themes and all four data boundary states. Remove decorative emoji, glassmorphism, and inconsistent hardcoded colors.

## 3. New test suites

| Proposed suite | Required coverage |
|---|---|
| `backend/tests/test_security.py` | JWT round-trip, expiration, signature, claim validation, algorithm restrictions |
| `backend/tests/test_portability_shims.py` | Logger keyword fields, decorator behavior, synchronous calls, fixture isolation |
| `backend/tests/test_tasks_kpi.py` | Known aggregates, empty inputs, zero denominators, day boundaries, repeated execution |
| `backend/tests/test_asset_risk.py` | Determinism, bounds, thresholds, missing values, timezone equivalence |
| `backend/tests/integration/test_kpi_persistence.py` | PostgreSQL aggregation, transaction rollback, idempotent persistence |
| `ai-service/tests/test_classifier.py` | Stable SHA-256 mapping, Unicode input, subprocess consistency, primary-model precedence |
| Frontend Vitest suites | Token parity, theme resolution, boundary-state rendering |
| Frontend Playwright suites | Keyboard navigation, theme switching, accessible map alternatives, recovery flows |

Keep pure tests independent of PostgreSQL, Redis, Celery workers, and external model services. Separate infrastructure-backed integration tests from portable unit suites. Register any new pytest markers before use because strict markers are enabled.

## 4. Verification and release gates

Run from the corresponding service directory with development dependencies installed.

```sh
# backend
ruff check app tests
pytest --cov=app --cov-report=term-missing

# ai-service
python -m pytest

# frontend
npm run typecheck
npm run test -- --run
npm run build
npm run test:e2e

# repository root
python -m json.tool tokens.json
```

- Maintain the configured backend coverage floor of 80%.
- Verify authentication compatibility and production dependency imports in a clean environment.
- Exercise KPI persistence against PostgreSQL and task registration with real Celery.
- Verify both themes against WCAG 2.1 AA, including actual rendered map controls and charts.
- Record test results, deployment prerequisites, and rollback instructions before release.
- Release authentication, analytics, and visual changes in independently reversible increments. Preserve prior configuration and data compatibility until verification completes.