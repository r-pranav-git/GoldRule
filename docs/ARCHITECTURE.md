# GoldRule Next – Architecture

## Request flow

```mermaid
flowchart TD
  Browser[Browser: existing Jinja + Bootstrap UI] -->|HTTPS / session| FastAPI[FastAPI application]
  FastAPI --> Auth[Session authentication + role checks + CSRF]
  FastAPI --> Services[Application services]
  Services --> Engine[Deterministic rule evaluation engine]
  Services --> Sim[Portfolio stress simulator]
  Services --> Audit[Hash-linked audit event writer]
  Services --> ORM[SQLAlchemy ORM]
  ORM --> MySQL[(MySQL 8.4)]
  FastAPI --> Export[CSV / XLSX reporting]
```

## Core entities

- **User**: account identity, password hash, role and active status.
- **Lender**: institution name/type/jurisdiction and explicit regulatory-scope confirmation.
- **RulePack**: immutable-by-version configuration with effective date, lender-type applicability, loan category, LTV tiers and source/clause metadata.
- **Loan**: loan reference, lender, category, outstanding amount and manually supplied eligible collateral value plus descriptive collateral fields.
- **Evaluation**: point-in-time calculation result, rule version, explanation, evaluation actor and timestamp.
- **AuditEvent**: actor/action/entity metadata and a SHA-256 hash linked to the previous event.

## Evaluation decision sequence

1. Validate collateral value.
2. Calculate `LTV = outstanding / eligible collateral value * 100`.
3. Require an active rule pack.
4. Require the rule pack effective date to have arrived.
5. Require lender applicability to have been explicitly confirmed.
6. Require the lender type to be listed in the rule pack.
7. Require the loan category to match.
8. Select the first matching amount tier and compare the LTV.
9. Return `PASS`, `BREACH` or `REVIEW` with a human-readable reason and structured check details.

## Security model in this MVP

- Passwords use PBKDF2-HMAC-SHA256 with per-password random salts.
- Signed server-side session cookies are used; set `SESSION_HTTPS_ONLY=true` behind HTTPS.
- State-changing HTML forms validate a session CSRF token.
- Role gates protect configuration, deletion, user administration, lender administration and audit access.
- Audit events are hash-linked and a verification endpoint detects modifications within the stored chain.

This is a student MVP security baseline, not a security certification. Add MFA, account lockout, password reset, session revocation, rate limiting, headers, external immutable audit anchoring and penetration testing before production.

## MySQL deployment

The Compose stack runs MySQL 8.4 and the FastAPI application. SQLAlchemy uses a `mysql+pymysql` connection URL. SQLite can be used for isolated tests. The app currently creates tables at startup for a convenient prototype; production deployments should use reviewed Alembic migrations as a controlled release step.
