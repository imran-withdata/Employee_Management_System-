# Employee Management System (EMS) — Backend

A secure, role-aware employee operations API built as a two-week educational prototype. It supports employee records, a reporting hierarchy, daily work updates, manager review, in-app notifications and a scheduled manager digest.

> **Prototype notice.** This project uses **fictional demo data only**. It is not intended for real employee records. Any move toward real HR data requires a separate security and privacy review. See [Known limitations](#known-limitations).

## Table of contents

1. [Features](#features)
2. [Tech stack](#tech-stack)
3. [Project structure](#project-structure)
4. [Getting started](#getting-started)
5. [Environment variables](#environment-variables)
6. [Supabase setup](#supabase-setup)
7. [Demo accounts](#demo-accounts)
8. [Roles and permissions](#roles-and-permissions)
9. [API overview](#api-overview)
10. [Security model](#security-model)
11. [Manager digest and mail sink](#manager-digest-and-mail-sink)
12. [Testing](#testing)
13. [Known limitations](#known-limitations)
14. [Out of scope](#out-of-scope)

## Features

- **Authentication:** login, logout, short-lived access tokens, rotating refresh tokens, password reset with one-time tokens.
- **Employee records:** HR creates, edits and deactivates employees; every user sees only what their role allows.
- **Organization hierarchy:** one primary manager per employee, a reporting tree, and HR-only manager reassignment with cycle protection.
- **Daily activity log:** one work-related update per employee per day, editable until a configured cutoff; managers see only their direct reports and can mark follow-up needed.
- **Notifications:** in-app notification history for review and reassignment events and for digests.
- **Manager digest:** an idempotent job that produces one summary per manager per day, with retry and duplicate protection (email goes to a local mail sink).
- **HR administration:** email schedule settings and a read-only audit trail.

## Tech stack

| Area | Choice |
|---|---|
| Framework | FastAPI, served with Uvicorn |
| Database | PostgreSQL on Supabase |
| ORM | SQLAlchemy |
| Validation | Pydantic |
| Passwords | Argon2id (`argon2-cffi`) |
| Tokens | JWT (`PyJWT`) for access tokens; opaque random refresh tokens |
| Config | `pydantic-settings` reading a `.env` file |

## Project structure

```
employee-management-system/
├── app/
│   ├── main.py             # app creation, routers mounted under /api/v1
│   ├── config.py           # settings read from .env
│   ├── database.py         # engine, session, Base, get_db
│   ├── security.py         # password hashing, JWT and refresh-token helpers
│   ├── dependencies.py     # get_current_user, get_current_hr
│   ├── permissions.py      # object-level permission rules
│   ├── models/             # SQLAlchemy tables
│   ├── schemas/            # Pydantic request and response shapes
│   ├── routers/            # HTTP layer: thin, no business rules
│   └── services/           # business rules, audit, notifications, digest
├── scripts/
│   ├── create_tables.py    # creates tables
│   └── seed.py             # inserts fictional demo data
├── .env.example            # variable names only, no real values
├── requirements.txt
└── README.md
```

Layering rule: **routers** translate HTTP to service calls and service errors to status codes; **services** hold the rules and know nothing about HTTP; **models** only describe tables.

## Getting started

### Prerequisites

- Python 3.10 or newer
- A Supabase project (or any PostgreSQL database)
- Git

### Steps

```bash
# 1. Clone
git clone https://github.com/imran-withdata/Employee_Management_System-.git
cd Employee_Management_System-

# 2. Create and activate a virtual environment
python -m venv venv
# Windows (PowerShell):  venv\Scripts\Activate.ps1
# macOS / Linux:         source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment
cp .env.example .env        # Windows: copy .env.example .env
# then edit .env and fill in the values (see the table below)

# 5. Create tables, then load demo data
python -m scripts.create_tables
python -m scripts.seed

# 6. Run the API
uvicorn app.main:app --reload
```

Open the interactive API documentation at **http://127.0.0.1:8000/docs**.

Run all commands from the project root (the folder that contains `app/`), not from inside `app/` or `scripts/`.

## Environment variables

Copy `.env.example` to `.env` and fill in the values. **Never commit `.env`.**

| Variable | Purpose | Example |
|---|---|---|
| `APP_NAME` | Application name | `Employee Management System` |
| `ENVIRONMENT` | Environment label | `development` |
| `DATABASE_URL` | PostgreSQL connection string | from your Supabase project |
| `JWT_SECRET_KEY` | Secret used to sign access tokens | a long random string |
| `JWT_ALGORITHM` | Signing algorithm | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access token lifetime | `30` |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Refresh token lifetime | `7` |
| `PASSWORD_RESET_EXPIRE_MINUTES` | Password reset token lifetime | `30` |
| `APP_TIMEZONE` | Timezone used for "today" and the log cutoff | `Asia/Dhaka` |
| `ACTIVITY_LOG_CUTOFF_HOUR` | Hour (0–23) after which daily logs can no longer be submitted or edited | `22` |
| `DIGEST_MAX_ATTEMPTS` | Maximum send attempts per digest job | `3` |
| `MAIL_SINK_DIR` | Folder where development emails are written | `mail_sink` |
| `MAIL_SINK_FORCE_FAIL` | Set to `true` to simulate delivery failure (for testing retry) | `false` |

Generate a signing secret with:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

## Supabase setup

1. Create a Supabase project and copy its PostgreSQL connection string into `DATABASE_URL` (use the SQLAlchemy-compatible form for the driver listed in `requirements.txt`).
2. Run `python -m scripts.create_tables` to create the tables.
3. **Enable Row Level Security (RLS) on every table.** Supabase exposes a public REST API for tables in the `public` schema. Tables created from SQLAlchemy may have RLS disabled, which would let anyone holding the public `anon` key read them. This backend connects with a direct PostgreSQL connection (not the Supabase REST API), so enabling RLS with no policies blocks the REST API completely while the backend keeps working. Run this once in the Supabase SQL Editor:

```sql
DO $$
DECLARE t text;
BEGIN
  FOREACH t IN ARRAY ARRAY[
    'employees', 'departments', 'activity_logs', 'audit_events',
    'revoked_tokens', 'refresh_tokens', 'password_reset_tokens',
    'notifications', 'email_settings', 'digest_jobs'
  ] LOOP
    EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', t);
  END LOOP;
END $$;
```

4. Keep the database password and any service keys out of source control.

## Demo accounts

`python -m scripts.seed` creates fictional users: one HR administrator, two managers (each with their own direct reports) and several employees, plus a few departments. The two-manager layout exists on purpose so that cross-team access can be tested. See `scripts/seed.py` for the demo emails and the demo password. These are fictional and for local use only.

## Roles and permissions

| Role | Summary |
|---|---|
| `HR_ADMIN` | Highest application role. Manages employees, departments, manager assignments, email settings and views audit events. |
| `MANAGER` | Views self and direct reports, reviews their reports' daily logs, receives the team digest. No access to unrelated teams. |
| `EMPLOYEE` | Views self, edits a limited subset of their own profile, submits and reads their own daily logs. |

Authenticated routes deny by default. Access to a specific record is checked on every request (object-level authorization), not just the role.

## API overview

All routes are served under `/api/v1`. Interactive documentation: `/docs`.

Note: the requirements' `GET /me` is exposed as `GET /api/v1/auth/me`.

### Auth

| Method | Path | Access |
|---|---|---|
| POST | `/auth/login` | Public, generic error on failure |
| POST | `/auth/refresh` | Valid refresh token; rotates it |
| POST | `/auth/logout` | Authenticated; revokes the access token (and refresh token if sent) |
| GET | `/auth/me` | Authenticated; caller identity and role |
| POST | `/auth/password-reset/request` | Public, same response whether or not the account exists |
| POST | `/auth/password-reset/confirm` | One-time token |

### Employees, departments, organization

| Method | Path | Access |
|---|---|---|
| POST | `/employees` | HR only |
| GET | `/employees` | HR: all. Manager: self and direct reports. Employee: self. Paginated |
| GET | `/employees/{id}` | Same visibility as above; otherwise 404 |
| PATCH | `/employees/{id}` | HR: allowed fields. Others: only their own name |
| PATCH | `/employees/{id}/manager` | HR only; audited; prevents self-management and cycles |
| POST | `/employees/{id}/deactivate` | HR only; revokes refresh tokens; audited |
| GET | `/employees/{id}/activity` | Same visibility as `GET /employees/{id}` |
| GET | `/departments` | Any authenticated user; paginated |
| POST | `/departments` | HR only |
| GET | `/organization/tree` | HR: whole tree. Manager: self and direct reports. Employee: self and own manager |
| GET | `/managers/{id}/reports` | HR: any manager. Manager: own id only |

### Daily activity logs

| Method | Path | Access |
|---|---|---|
| POST | `/activity-logs` | Own log only; one per day; editable until the cutoff hour |
| GET | `/activity-logs/mine` | Own logs |
| GET | `/activity-logs/team` | HR: all active employees. Manager: direct reports, with submitted/missing status |
| GET | `/activity-logs/completion` | HR or manager; daily completion summary |
| GET | `/activity-logs/{id}` | Owner, the owner's manager, or HR; otherwise 404 |
| PATCH | `/activity-logs/{id}/review` | Manager of the log's owner only |

### Notifications and administration

| Method | Path | Access |
|---|---|---|
| GET | `/notifications` | Caller's own notifications |
| GET | `/admin/audit-events` | HR only; filterable and paginated; read-only |
| GET | `/admin/email-settings` | HR only |
| PATCH | `/admin/email-settings` | HR only; audited |
| POST | `/admin/digests/preview` | HR only; sends and stores nothing |
| POST | `/admin/digests/run` | HR only; idempotent |

### Health

| Method | Path | Access |
|---|---|---|
| GET | `/health` | Public; no secrets or environment details |

## Security model

Every request passes four checks in order:

```mermaid
flowchart LR
  A[Request] --> B[1. Authentication]
  B --> C[2. Role check]
  C --> D[3. Object-level check]
  D --> E[4. Database and audit]
```

- **Passwords:** hashed with Argon2id. Plain passwords are never stored or logged.
- **Access tokens:** short-lived JWTs (default 30 minutes) sent in the `Authorization: Bearer` header. Each token carries a unique `jti`. Logout stores the `jti` in a revocation table, which every request checks.
- **Why header-based JWT rather than cookies:** it is simple to reason about and avoids CSRF exposure. The trade-off is that the client must store the token safely.
- **Refresh tokens:** random opaque values. Only a SHA-256 hash is stored. Each token can be used once: using it revokes it and issues a new one. Deactivating a user or completing a password reset revokes their refresh tokens.
- **Authorization:** role checks plus object-level checks on every request. Access to someone else's record returns **404**, identical to a missing record, so record existence is not leaked.
- **No account enumeration:** login failures use one generic message; password-reset requests return the same response for existing and unknown emails.
- **Input validation:** Pydantic schemas validate all input with field-level errors. Request schemas do not contain fields a caller must not set, which also prevents mass-assignment. Response schemas never include `password_hash`.
- **Database access:** parameterized queries through the ORM. Pagination with a maximum page size on collections.
- **Audit trail:** sensitive events are recorded in `audit_events` with ids and field names only, never passwords, tokens, emails or comment text.
- **Secrets:** kept in `.env`, excluded from Git.
- **Row Level Security:** enabled on all Supabase tables so the public REST API cannot read them.

### Audited events

Manager reassignment, employee deactivation, log review, digest runs, email-settings changes, and authentication and employee-management events (login success and failure, logout, password reset, employee creation, role and profile changes).

## Manager digest and mail sink

`POST /admin/digests/run` builds one summary per eligible manager (an active manager with at least one active direct report) for a given date. Subjects contain no employee details.

- One `digest_jobs` row exists per (manager, date) pair, enforced by a unique constraint. This is what prevents duplicates.
- A job is claimed (`pending` or `failed` becomes `sending`) with an atomic update before any email is sent, so two concurrent runs cannot both send.
- A failure marks only that manager's job as `failed` and increments `attempts`. Re-running retries failed jobs up to `DIGEST_MAX_ATTEMPTS`.
- Successful jobs are never sent again, and each creates one in-app notification.
- **No real email is sent.** Each email is written as a text file into `MAIL_SINK_DIR` (default `mail_sink/`, excluded from Git). Set `MAIL_SINK_FORCE_FAIL=true` to simulate failures.

The digest logic lives in a service that does not depend on HTTP, so it can also be triggered by a scheduled job.

## Testing

Testing is currently manual, through the interactive docs at `/docs` (use **Authorize** and paste an access token). Key scenarios to verify:

- A manager cannot read another manager's employees, logs or reports (404).
- An employee cannot read a colleague's log (404) or call HR-only routes (403).
- A user cannot change their own role (403).
- Logging in with a wrong email and with a wrong password returns the same response.
- A logged-out token and a reused refresh token are rejected (401).
- Running the digest twice for the same date sends one email per manager; a failed run can be retried without duplicates.
- Audit events exist for each sensitive change and contain no secrets.

## Known limitations

This is a prototype. The following are known and intentional.

- Fictional demo data only; not suitable for real employee records.
- Email is written to a local mail sink, not delivered. There is no real SMTP integration, so delivery is not guaranteed.
- No automated test suite; verification is manual.
- No SSO or MFA. HR accounts are protected by password only.
- Rate limiting on login and password reset is minimal or absent (password-reset tokens are limited per user per hour).
- Expired rows in `revoked_tokens`, `refresh_tokens` and `password_reset_tokens` are not cleaned up, and old audit events and notifications are not purged.
- Digest delivery follows an "at most once" policy: if a send succeeds but its status cannot be saved, the job can stay in `sending` and is not retried automatically.
- Failed digest jobs are retried only on the next run; there is no automatic retry loop or built-in scheduler.
- Audit `details` deliberately record ids and field names, not old and new values.
- Password-reset and digest emails are simulated, so the reset token is printed to the server console in development.
- Password reset lets previously issued access tokens live until they expire (default 30 minutes); only refresh tokens are revoked.
- Concurrent edits of email settings are last-write-wins.
- The database connection uses a privileged role; a dedicated least-privilege database role is recommended before any real use.
- Audit date filters use the database's UTC day, not local time.
- There is no frontend in this repository.

## Out of scope

Payroll, benefits, recruiting, legal employee records, biometric or keystroke tracking, formal performance reviews, SSO and MFA integrations, real production employee data, and guaranteed email delivery.
