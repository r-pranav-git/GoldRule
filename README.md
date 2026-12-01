# GoldRule Next 2.1

**Gold loan regulatory compliance and portfolio risk management — an explainable decision-support prototype.**

GoldRule is a web application concept for managing gold-loan portfolios, evaluating configurable loan-to-value (LTV) rules, reviewing risk alerts, and exploring hypothetical collateral-price scenarios. It is built with FastAPI, SQLAlchemy, MySQL, Jinja templates, Bootstrap, and JavaScript.

> **Important:** GoldRule is an educational demonstration, not a certified regulatory-compliance product, legal interpretation, or lending decision system. Use synthetic data only. Rule thresholds and source mappings must be reviewed by qualified compliance professionals before any real-world use. `PASS`, `BREACH`, and `REVIEW` are workflow signals; the application must not be used to automatically approve or reject loans.

## Features

- **Portfolio dashboard** — portfolio summary, loan status indicators, and dashboard trend data.
- **Loan management** — create and view loan records, inspect loan details, and run loan-level evaluations.
- **Lender registry** — maintain lender records and record whether regulatory scope has been confirmed.
- **Versioned rule packs** — configure rule versions, effective dates, thresholds, and applicability information.
- **Explainable LTV evaluation** — deterministic calculations with `PASS`, `BREACH`, or `REVIEW` outcomes and explanatory details.
- **Collateral valuation lab** — calculate an indicative value from eligible weight and a manually entered price per gram, with valuation history.
- **Portfolio stress simulator** — explore hypothetical gold-price changes and review loan-level stressed LTV results. Simulation results are stored separately and should not alter source loan records.
- **Risk alert centre** — review and update the status of generated risk alerts.
- **Audit history** — record key application actions and provide an audit-chain verification endpoint.
- **Reports and exports** — portfolio exports in CSV and Excel formats, plus a PDF portfolio report.
- **Authentication and roles** — login with role-based access checks for application functions.
- **API documentation** — interactive FastAPI documentation at `/docs`.

## Technology stack

| Layer | Technology |
|---|---|
| Backend | Python, FastAPI |
| ORM / database access | SQLAlchemy 2 |
| Database | MySQL 8.4 (Docker Compose); SQLite fallback for local development/testing |
| Frontend | HTML, Jinja2, Bootstrap, CSS, JavaScript |
| Charts | Chart.js |
| Migrations | Alembic configuration |
| Reports | ReportLab, OpenPyXL |
| Testing | Pytest |
| Runtime | Uvicorn, Docker, Docker Compose |

## Quick start — Windows

### Prerequisites

- Windows 10/11
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed and running
- Git (if cloning the repository)

### 1. Get the source code

Clone the repository:

```bash
git clone https://github.com/r-pranav-git/GoldRule.git
cd GoldRule
```

If the repository contains the application inside a subfolder, change into the folder containing `main.py` and `docker-compose.yml` before continuing.

### 2. Configure environment variables

Copy the example environment file:

```bat
copy .env.example .env
```

For a local demonstration, review `.env`. Replace the example `SECRET_KEY` and database passwords with your own values before sharing or deploying the application. Do not commit `.env` to Git.

### 3. Start the application

From the directory containing `docker-compose.yml`, run:

```bash
docker compose up --build -d
```

Alternatively, on Windows, run:

```bat
run.bat
```

### 4. Open GoldRule

- Login: <http://localhost:8000/login>
- Dashboard: <http://localhost:8000/>
- API documentation: <http://localhost:8000/docs>
- Health check: <http://localhost:8000/health>

**Initial demonstration login** (if the database is freshly initialized and automatic seeding is enabled):

```text
Username: admin
Password: ChangeMe123!
```

Change the demo password before sharing the running application. These are development demonstration credentials, not secure production credentials.

### 5. Stop the application

```bash
docker compose down
```

This stops the containers but normally preserves the database volume.

> **Warning:** `docker compose down -v` removes named volumes and can permanently delete the local database. Do not use it if you need to preserve your data.

## Run locally without Docker

A local run requires Python and a database configuration. For a quick development/test run, the application can use its SQLite fallback when no MySQL `DATABASE_URL` is configured.

```bash
python -m venv .venv
```

Activate the environment:

```bat
.venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Start the server:

```bash
uvicorn main:app --reload
```

Open <http://localhost:8000>.

For MySQL, configure `DATABASE_URL` in `.env` to point to your MySQL server and ensure the database and user exist before starting the application.

## Main application pages

| Page | Route | Purpose |
|---|---|---|
| Login | `/login` | User sign-in |
| Dashboard | `/` | Portfolio overview |
| Loans | `/loans` | Browse the loan portfolio |
| Add loan | `/loans/new` | Create a loan record |
| Loan details | `/loans/{loan_id}` | View a loan and its evaluation history |
| Lenders | `/lenders` | Manage lender records |
| Rules | `/rules` | Configure and review rule packs |
| Valuation | `/valuation` | Indicative collateral valuation and history |
| Simulator | `/simulator` | Run hypothetical portfolio stress scenarios |
| Alerts | `/alerts` | Review risk alerts |
| Audit | `/audit` | View audit events |
| Users | `/users` | User administration |
| Reports | `/reports/page` | Access report exports |

## API endpoints

FastAPI's interactive API documentation is available at `/docs`.

Some application endpoints include:

| Endpoint | Purpose |
|---|---|
| `GET /health` | Application/database health check |
| `GET /api/summary` | Portfolio summary data |
| `GET /api/loans` | Loan data |
| `POST /api/simulate` | Run a stress scenario |
| `GET /api/audit/verify` | Verify the audit hash chain |
| `GET /api/dashboard/trends` | Dashboard trend data |
| `GET /api/simulations` | Simulation history |
| `GET /api/valuation/history/{loan_id}` | Valuation history for a loan |
| `GET /reports?format=csv` | CSV export |
| `GET /reports?format=xlsx` | Excel export |
| `GET /reports/pdf` | PDF portfolio report |

Routes may require an authenticated session. Refer to `/docs` and the application code for request parameters and access requirements.

## Compliance calculation overview

The prototype uses the following simplified calculations:

```text
Indicative collateral value = eligible gold weight × entered price per gram

LTV (%) = outstanding loan amount ÷ eligible collateral value × 100
```

The rule engine checks the configured rule pack, effective date, lender applicability, loan category, and available inputs. It returns one of the following workflow outcomes:

- **PASS** — the supplied data meets the configured threshold.
- **BREACH** — the supplied data exceeds the configured threshold.
- **REVIEW** — required information is missing, the rule is not applicable, or applicability cannot be confirmed.

The entered price is a manual illustrative input, not a live market feed. This simplified valuation calculation does not independently implement the complete legally prescribed gold valuation methodology. Regulatory scope and rule interpretation must be confirmed by qualified professionals.

## Demonstration data

The application seeds synthetic demonstration records when automatic seeding is enabled and the relevant tables are empty. The seed dataset includes 25 sample loans and example lender records.

- All borrower and loan records are synthetic.
- Do not replace the sample data with real customer information for a public demonstration.
- A lender category alone does not establish regulatory applicability. Scope must be explicitly reviewed and confirmed.
- The sample rule pack is illustrative and is not legal certification.

## Project structure

```text
goldrule/
├── app/
│   ├── api/             # API package
│   ├── core/            # Configuration and security helpers
│   ├── db/              # SQLAlchemy database setup
│   ├── models/          # Database entities
│   ├── schemas/         # API schema package
│   └── services/        # Rule engine, audit, and seed services
├── docs/
│   ├── ARCHITECTURE.md
│   └── DEMO_CHECKLIST.md
├── migrations/          # Alembic configuration and revisions
├── scripts/             # Database upgrade helper scripts
├── static/
│   ├── css/
│   ├── js/
│   └── sample_loans.csv
├── templates/            # Jinja2 pages
├── tests/                # Pytest tests
├── main.py
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── alembic.ini
├── .env.example
├── run.bat
└── run.sh
```

## Run tests

Activate the virtual environment, install the requirements, then run:

```bash
pytest -q
```

The tests currently included in the repository cover selected rule-engine and valuation calculations. They do not constitute comprehensive security, integration, or production-readiness testing.

## Database and upgrades

The application uses SQLAlchemy models and includes Alembic configuration for schema evolution. Review the migration files and database state before applying schema changes.

For an existing MySQL database:

1. Back up the database.
2. Review `scripts/upgrade_mysql_2_1.sql`.
3. Apply the upgrade script only if it matches your current schema and has not already been applied.
4. Start the updated application and verify the database and key workflows.

Do not run upgrade scripts repeatedly without checking their effects. For a fresh disposable demo database only, you may recreate the database volume, but this deletes stored data.

## Security and production limitations

This repository is intended for local development and academic/technical demonstration. It is **not production-ready or security-certified**.

Before any real deployment, the application would require, at minimum:

- A security review of authentication, authorization, session handling, CSRF protections, and every state-changing route.
- Production secret management, secure cookie settings, HTTPS, and a hardened reverse proxy.
- Institution-level tenant isolation and access-control testing.
- MFA/SSO, account recovery, account lockout, and session revocation as required.
- Reviewed database migrations, backups, restore testing, monitoring, and disaster recovery.
- Independent security testing, dependency review, and accessibility testing.
- Legal and compliance review of every rule, source reference, institution scope, and valuation methodology.

GoldRule does not provide live gold prices, legal advice, certified regulatory interpretations, or automated lending decisions.

## Demo walkthrough

For a suggested presentation sequence, see [`docs/DEMO_CHECKLIST.md`](docs/DEMO_CHECKLIST.md). A typical walkthrough is:

1. Sign in using the local demo account.
2. Review the synthetic portfolio dashboard.
3. Open a sample loan and inspect its LTV evaluation.
4. Review lender scope and versioned rule configuration.
5. Calculate an indicative collateral value.
6. Run a hypothetical negative gold-price stress scenario.
7. Review generated alerts.
8. Export a portfolio report.
9. Inspect the audit history and API documentation.

## Contributing

Issues and suggestions are welcome. For proposed changes to compliance logic, include the intended source, effective date, applicability assumptions, and tests. Do not present unverified regulatory interpretations as authoritative.

## License

No license has been specified yet. Unless a license is added to this repository, standard copyright restrictions apply and reuse or redistribution is not automatically granted.

---

**Project:** GoldRule Next 2.1  
**Repository:** [r-pranav-git/GoldRule](https://github.com/r-pranav-git/GoldRule)
