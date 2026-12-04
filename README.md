
# MekWOK — Production Web/PWA

# MekWok — Production Web/PWA

MekWOK is a mobile-first talent marketplace for Cameroon, connecting employers and job seekers across the country's economy, from agriculture, fisheries, forestry and extractives to household, childcare, transport, automotive, beauty, media and community services, alongside SME roles, junior freelance work and structured apprenticeships. The application is designed so the same backend can later support native mobile clients.

## What is included

- Flask application factory and modular blueprints
- PostgreSQL-ready SQLAlchemy data model
- SQLite fallback for local development
- Secure authentication and role-based access: talent, employer, admin
- Talent profiles, skills, trust score and verification status
- Employer business profiles and verification status
- Opportunity creation, search, filtering and management
- Skill-based match scoring and recommendations
- Applications and employer pipeline statuses
- Saved opportunities
- In-platform messaging and notifications
- Apprenticeship records and acceptance/management workflow
- Apprenticeship learning milestones with talent evidence submissions and employer feedback
- Skill assessments and scoring
- Reviews and feedback records
- Payment data model + provider-neutral payment service
- Audit-ready schema for operational logging
- JSON application logs with request IDs and optional Sentry error monitoring
- Local-development and S3-compatible private object storage for CVs and talent avatars
- User/job reporting, rate-limited intake, and an audited admin moderation queue
- Docker Compose PostgreSQL daily backups with weekly isolated restore tests
- Global CSRF protection
- Rate limiting
- Secure password hashing using Werkzeug scrypt
- Security headers and optional proxy/HTTPS configuration
- PWA manifest, service worker, icons and mobile navigation
- Docker and PostgreSQL Compose setup
- Render deployment definition
- Demo seeding commands
- Pytest smoke tests

## Important production note

This repository is a production-oriented foundation, but it is not a claim that every external integration is live. SMTP delivery and payment processing require provider credentials and business onboarding. MekWOK’s planned payment provider is PayUnit, but checkout and disbursements are not connected: the billing flow only creates pending references, and apprenticeship allowance transfers must be arranged manually until the official PayUnit API details, merchant setup, and callback verification are implemented.

This repository is a production-oriented foundation, but it is not a claim that every external integration is live. SMTP delivery and payment processing require provider credentials and business onboarding. MekWok’s planned payment provider is PayUnit, but checkout and disbursements are not connected: the billing flow only creates pending references, and apprenticeship allowance transfers must be arranged manually until the official PayUnit API details, merchant setup, and callback verification are implemented.


## 1. Local setup — Windows

Install Python 3.12, then run these commands from the repository directory in PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
flask --app wsgi:app bootstrap-db
flask --app wsgi:app seed-assessments
flask --app wsgi:app seed-demo
python run.py
```

Open `http://127.0.0.1:5000`.

### Email delivery with Gmail / Google Workspace

The app sends verification and password-reset emails through the configured SMTP server. For Gmail, enable 2-Step Verification and create an App Password in your Google Account. Use that App Password—not your normal Google password—for `MAIL_PASSWORD`.

The `.env.example` file contains SMTP placeholders. Add the values to your local `.env` without overwriting existing secrets:

```text
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USERNAME=your-verified-sender@gmail.com
MAIL_PASSWORD=your-google-app-password
MAIL_DEFAULT_SENDER=your-verified-sender@gmail.com
MAIL_USE_TLS=1
MAIL_USE_SSL=0
PUBLIC_BASE_URL=http://127.0.0.1:5000
```

Keep `.env` out of source control. Restart MekWOK after changing it, then send a test message with:

```powershell
flask --app wsgi:app send-test-email recipient@example.com
```

The local `PUBLIC_BASE_URL` is only reachable on this computer. Set it to the deployed HTTPS origin before sending verification or reset links to other users.

Demo accounts created by `seed-demo`:

- Talent: `demo.talent@mekwok.local` / `DemoTalent@123`
- Employer: `demo.sme@mekwok.local` / `DemoEmployer@123`

Do not use demo credentials in a production environment.

## 2. Local setup — Linux

Install Python 3 and its `venv` support, then run these commands from the repository directory in a Bash-compatible shell:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if [ ! -f .env ]; then cp .env.example .env; fi
flask --app wsgi:app bootstrap-db
flask --app wsgi:app seed-assessments
flask --app wsgi:app seed-demo
python run.py
```

## 3. Admin account

After installing dependencies:

```bash
flask --app wsgi:app create-admin
```

With SMTP configured, this sends a verification link to the admin email. Set `MAIL_*` and `PUBLIC_BASE_URL` in `.env`; if delivery fails, the command reports it, and the admin can request another link at `/auth/verify` after logging in. Then use the email/password you supplied at `/auth/login`.

## 4. PostgreSQL

Set `DATABASE_URL` in `.env` to a PostgreSQL connection string, for example:

```text
postgresql+psycopg://mekwok:strong-password@localhost:5432/mekwok
```

Then run:

```bash
flask --app wsgi:app bootstrap-db
flask --app wsgi:app seed-assessments
```

For schema evolution, use Flask-Migrate:

```bash
flask --app wsgi:app db init
flask --app wsgi:app db migrate -m "initial schema"
flask --app wsgi:app db upgrade
```

Once real migration history exists, use `db upgrade` during deployment instead of relying on `bootstrap-db` for schema changes.

## 5. Docker

```bash
docker compose up --build
```

The web service is exposed at `http://localhost:8000`.

## 6. Render

The included `render.yaml` provisions a web service and PostgreSQL database. For a new deployment:

1. Push this repository to GitHub.
2. Create a Render Blueprint from the repository.
3. Review the generated database connection.
4. Set `TRUSTED_HOSTS` to your real domain once known.
5. Set `SESSION_COOKIE_SECURE=1`.
6. Configure SMTP before relying on password-reset email.
7. Configure Redis for rate limiting when you have multiple instances.

For production, prefer a managed Redis/Valkey service rather than the in-memory limiter store.

## 7. Directory structure

```text
MekWOK_Production/
├── app/
│   ├── __init__.py
│   ├── config.py
│   ├── cli.py
│   ├── extensions.py
│   ├── models.py
│   ├── routes.py
│   ├── auth/
│   ├── main/
│   ├── talent/
│   ├── employer/
│   ├── admin/
│   ├── api/
│   ├── services/
│   ├── utils/
│   ├── templates/
│   └── static/
├── tests/
├── docs/
├── scripts/
├── migrations/
├── Dockerfile
├── docker-compose.yml
├── render.yaml
├── Procfile
├── requirements.txt
└── wsgi.py
```

## 8. Recommended next engineering steps

1. Integrate PayUnit checkout and disbursements through `app/services/payments.py` after obtaining the official API specification and merchant credentials; verify callbacks against PayUnit transaction status before updating payment records.
2. Configure SMTP for email verification. Verified email is required for applications, messaging, job posting, billing and identity/business verification requests.
3. Configure the generic manual identity/business review process to match applicable compliance rules before requesting sensitive evidence; the current workflow does not collect identity documents.
4. Set `RATELIMIT_STORAGE_URI` to a shared Redis/Valkey URL for multi-instance deployments. Docker Compose includes a Valkey service for local and self-hosted use.
5. Configure `SENTRY_DSN` to enable error monitoring; application logs are emitted as JSON to stdout.
6. Configure `OBJECT_STORAGE_BUCKET` (and optional endpoint/region settings) to use private S3-compatible storage. Copy existing files from `instance/uploads/` into the configured bucket prefix before switching an existing deployment.
7. Docker Compose includes daily PostgreSQL backups and weekly isolated restore tests. For other hosting platforms, schedule `scripts/postgres-backup.sh` with PostgreSQL client tools and copy archives to encrypted off-host storage.
8. Review user/job reports in the admin dashboard: check the relevant profile/listing and evidence, then record the evidence checked and decision rationale in the required review note before resolving or dismissing a report. Escalate immediate safety risks through the incident process. Base actions on corroborated policy violations, never report volume; reports do not automatically lower trust scores or disable accounts.
9. Add employer subscriptions and invoices after validating willingness to pay.
10. Build the Android client against `/api/v1` only after the web marketplace has validated product-market fit.
