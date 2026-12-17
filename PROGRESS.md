# PROGRESS.md — Da Nang Public Infrastructure System Revival

## Handoff Anchor
- **Active Task:** DANANG-INFRA-REVIVAL-V2 (PyJWT Migration, KPI Rollup & Asset Risk Scoring, SHA-256 AI Classifier, Governance & Tests)
- **Current State:** VERIFIED_PASS
- **Active Environment:** Python 3.11 (`pytest`, `PyJWT`, `bcrypt`)
- **Target Files:** `DESIGN.md`, `tokens.json`, `docs/REVIVAL_PLAN.md`, `backend/app/core/security.py`, `backend/app/core/logging.py`, `backend/app/workers/tasks_kpi.py`, `backend/app/services/analytics.py`, `backend/app/modules/analytics/router.py`, `backend/tests/test_kpi_and_analytics.py`, `ai-service/app/classifier.py`, `ai-service/app/main.py`, `ai-service/tests/test_classifier.py`, `README.md`
- **Last Verification:** `verify_ast.py` (`backend` `68/68`, `ai-service` `5/5`, `tokens.json` `1/1` `[AST_PASS]`, exit `0`); `ai-service` `pytest -v` (`18 passed in 1.43s`, exit `0`); `backend` `pytest tests/test_security.py tests/test_codes.py tests/test_kpi_and_analytics.py -v` (`50 passed in 1.90s`, exit `0`); static scan (`emoji=0`, `md5=0`, `utcnow=0`). *(Note: `test_geo.py`, `test_health.py`, `test_state_machine.py` require `geoalchemy2`/`slowapi`/`asyncpg` from full Docker/venv environment).*
- **Next Immediate Action:** Complete (pushed to `origin/main`).
- **Blockers / Risks:** None for pure unit/AI suites; full PostGIS integration tests run inside Docker Compose.

---

## Verification Ledger (Default-FAIL Contract)

| Task ID | Description | Status | Command | Exit Code | Output Digest | Date |
|---|---|---|---|---:|---|---|
| **DN-01** | Governance (`DESIGN.md`, `tokens.json`, `REVIVAL_PLAN.md`) | [x] PASS | `verify_ast.py` | `0` | `68/68 + 5/5 + 1/1 [AST_PASS]` | 2026-12-17 |
| **DN-02** | `ai-service` SHA-256 classifier, structlog shim & tests | [x] PASS | `py -3.11 -m pytest -v` (`ai-service/`) | `0` | `18 passed in 1.43s` | 2026-12-17 |
| **DN-03** | `backend` PyJWT + `bcrypt` migration, KPI rollup, risk scoring & tests | [x] PASS | `py -3.11 -m pytest tests/test_security.py tests/test_codes.py tests/test_kpi_and_analytics.py -v` | `0` | `50 passed in 1.90s` | 2026-12-17 |
| **DN-04** | Static scan (`emoji=0`, `md5=0`, `utcnow=0`) & zero-emoji `README.md` | [x] PASS | Python static scan | `0` | `0` violations | 2026-12-17 |
