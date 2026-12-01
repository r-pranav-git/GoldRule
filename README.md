# GoldRule Next

GoldRule Next is an educational, explainable gold-loan compliance decision-support prototype. It retains the original navy/gold dashboard visual language and upgrades the backend to a modular FastAPI + SQLAlchemy architecture with MySQL as the intended database.

> **Important:** This is not a certified compliance product or legal interpretation. Seeded rule thresholds are illustrative. Use synthetic data only. Confirm institution and product applicability, valuation methodology, effective dates, source clauses and legal interpretation with qualified compliance professionals before operational use. `PASS`, `BREACH` and `REVIEW` are workflow signals, not loan approval/rejection decisions.

## Features implemented

- Existing GoldRule visual design retained (HTML/Jinja, Bootstrap, CSS and JavaScript).
- FastAPI server-rendered application and JSON APIs.
- MySQL 8.4 via Docker Compose; SQLite is available for lightweight local tests.
- SQLAlchemy 2 models and Alembic migration setup.
- Session login, PBKDF2 password hashing, CSRF tokens and role checks.
- Roles: `admin`, `compliance_officer`, `analyst`, `viewer` (destructive/configuration actions restricted).
- Lender registry with lender type and explicit compliance scope-confirmation field; the rule engine returns REVIEW until the lender scope is confirmed.
- Loan creation, details, evaluation history, CSV import and CSV/XLSX export.
- Versioned rule packs; activating a new version deactivates the previous active version.
- Deterministic, explainable LTV engine with applicability checks for lender type, loan category and effective date.
- Portfolio dashboard and collateral-value stress simulation (does not modify stored loan records).
- Hash-linked audit event records and an audit-chain verification endpoint.
- Health endpoint, OpenAPI docs and unit tests.

## Quick start (recommended: Windows / Docker Desktop)

1. Install Docker Desktop and start it.
2. Extract the project folder.
3. Copy `.env.example` to `.env`.
4. From the project folder run:

   ```bash
   docker compose up --build
   ```

5. Open <http://localhost:8000>.
6. Sign in with the initial demo account:
   - Username: `admin`
   - Password: `ChangeMe123!`

Change the demo password before sharing the application. The demo secret and database passwords in `.env.example` are development-only values. Never use them in a public deployment.

## Run the Python app outside Docker

1. Start a MySQL 8 server and create a database/user matching your `.env` values.
2. Copy `.env.example` to `.env` and change `DATABASE_URL` host to `127.0.0.1`, port to your MySQL port (the Compose mapping is `3307`), and rotate all passwords/secrets.
3. Create and activate a virtual environment, then install dependencies:

   ```bash
   python -m venv .venv
   # Windows: .venv\Scripts\activate
   # macOS/Linux: source .venv/bin/activate
   pip install -r requirements.txt
   uvicorn main:app --reload
   ```

For a quick isolated code/test run without MySQL, remove/rename `.env` so the app uses its SQLite fallback. This is not the selected deployment database; it is only a developer convenience.

## Useful URLs

- `/` – portfolio dashboard
- `/loans` – loan portfolio
- `/loans/new` – add loan
- `/loans/{id}` – loan detail and evaluation history
- `/simulator` – stress testing
- `/rules` – versioned rule configuration
- `/lenders` – lender registry (admin/compliance officer)
- `/users` – user management (admin)
- `/audit` – audit history (admin/compliance officer)
- `/api/audit/verify` – verify hash chain (authenticated admin/compliance officer)
- `/reports?format=csv` or `/reports?format=xlsx` – export
- `/api/summary`, `/api/loans`, `/api/simulate` – authenticated APIs
- `/health` – database health check
- `/docs` – FastAPI Swagger documentation

## Default demo data

The first startup creates one administrator, four synthetic lender records, one illustrative consumption-loan rule pack and ten synthetic loans. Seed runs only when the relevant tables are empty. The Nidhi demo lender is deliberately not included in the seeded RBI-style rule pack's applicability list, so the engine returns `REVIEW` rather than applying those LTV tiers to it.

## Rule engine behaviour

The engine calculates `LTV = outstanding / eligible_collateral_value * 100`. It only evaluates a threshold when an active rule pack exists, its effective date has arrived, the lender type is in its applicability list and the loan category matches. Otherwise it returns `REVIEW` with an explanation. The current user-entered collateral value is treated as an already-eligible value; the system does not yet independently compute the full legally prescribed gold valuation.

## Tests

```bash
pytest -q
```

## Migrations

Models are currently created with SQLAlchemy metadata at startup for this initial delivery. Alembic is configured for subsequent schema evolution. To generate a migration after changing models:

```bash
alembic revision --autogenerate -m "describe schema change"
alembic upgrade head
```

For production, remove automatic `create_all` and run reviewed migrations as a deployment step.

## Project structure

```text
goldrule/
├── app/
│   ├── core/       # settings and security helpers
│   ├── db/         # SQLAlchemy base/session
│   ├── models/     # users, lenders, loans, rule packs, evaluations, audit
│   ├── schemas/    # reserved for API request/response schemas
│   ├── services/   # rule engine, audit, seeding
│   └── api/        # reserved for router extraction
├── templates/      # existing Jinja/HTML interface + auth/admin pages
├── static/         # retained CSS and JS assets
├── migrations/     # Alembic setup
├── tests/
├── main.py
├── Dockerfile
└── docker-compose.yml
```

## Before production

- Add formal password reset, MFA, account lockout and session revocation.
- Add CSRF coverage to every state-changing API and rate limiting.
- Add a maker-checker workflow for rule changes and explicit approval of source/clause mappings.
- Review the audit-chain threat model; hash chaining alone is not equivalent to externally anchored immutable storage.
- Implement complete RBI valuation rules and other applicable controls only after legal/compliance sign-off.
- Add database backups, encryption, secret management, observability, monitoring and disaster recovery.
- Add integration, concurrency, security and accessibility tests.
- Deploy behind HTTPS and a hardened reverse proxy; set secure cookies and production secrets.
