# Policy Quote & Underwriting Engine

Full-stack insurance quoting and underwriting platform built with **Python, FastAPI, React, PostgreSQL, Redis, and k6**.

## Architecture Highlights

- **Multi-Step React Frontend (`frontend/`)**:
  - 4-step quoting wizard: Applicant Risk Profile → Coverage Tier & Riders → Underwriting Audit Breakdown → Idempotent Policy Binding.
  - Quotes & Policies explorer for inspecting relational audit trails and bound policies.
- **FastAPI REST APIs (`backend/app/api/`)**:
  - `POST /quotes`, `GET /quotes`, `GET /quotes/{quote_id}`
  - `POST /policies/bind`, `GET /policies`, `GET /policies/{policy_id}`
  - `GET /rates` (high-frequency cached rate lookup with `X-Cache: HIT|MISS`)
  - `GET /health`
  - Pydantic v2 schema validation, `Idempotency-Key` enforcement with SHA-256 payload conflict detection, and a uniform structured JSON error envelope (`{"error": {"code", "message", "details", "request_id"}}`).
- **Underwriting Rule Engine (`backend/app/engine/`)**:
  - Deterministic rules evaluating eligibility gates, asset exposure limits, regional hazards, driver/applicant age, claims history, credit tiers, deductibles, and optional riders.
  - Persists every rule evaluation to `underwriting_audit_logs` in PostgreSQL.
- **PostgreSQL & Redis Optimization (`backend/app/db/`, `backend/app/cache/`)**:
  - Composite B-tree indexes (`ix_rate_lookup_composite`, `ix_quotes_email_status_created`, `ix_audit_quote_evaluated`, `ix_idempotency_lookup`).
  - Redis cache-aside rate lookups with startup cache warming.
- **k6 Load Testing (`k6/`)**:
  - `k6/rate_lookup_test.js`: validates p95/p99 latency and >95% Redis cache hit rate.
  - `k6/load_test.js`: validates concurrent `/quotes` + `/policies/bind` + idempotent replay under load.

## Quick Start (Docker Compose)

```bash
docker compose up --build
```

- Frontend: `http://localhost:5173`
- Backend API & Swagger Docs: `http://localhost:8000/docs`

### Run k6 Load Tests

```bash
docker compose --profile loadtest run --rm k6
```

Or run the rate lookup benchmark directly:

```bash
docker compose --profile loadtest run --rm --entrypoint k6 k6 run /scripts/rate_lookup_test.js
```

## Local Development

### Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Run backend tests:

```bash
cd backend
pytest -v
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```
