# Chezaport

Chezaport is a football information and analytics platform built on
[FastApiBackbone](https://github.com/safuh/FastApiBackbone). The MVP is a modular
monolith with a responsive same-origin web dashboard, provider-neutral sports
domain, ingestion boundary, public read API, and deterministic football analytics.

**Stack:** Python 3.11+ · FastAPI · Pydantic v2 · SQLAlchemy 2.x · Alembic ·
SQLite (local) · PostgreSQL (staging/production) · Docker Compose.

## MVP scope

- Canonical sports catalogue: sports, countries, competitions, seasons, teams,
  players, venues, memberships, fixtures, and provider ID mappings.
- Provider-neutral normalized schemas, capability-based provider routing,
  bounded retry policy, and transaction-safe/idempotent ingestion services.
- Versioned read API for competitions, fixtures, match reports, standings, team form,
  head-to-head results, player career records, team player contributions, and
  competition/player leaderboards.
- Optional Argon2/JWT identity composition with registration, login, refresh
  rotation, logout, refresh-token revocation, and least-privilege viewer/operator/admin roles.
- Responsive first-party dashboard for competition selection, standings,
  fixtures/results, match-centre reports, team performance, player careers,
  and historical team contribution rankings.
- Health/readiness endpoints, correlation IDs, structured logging, migrations,
  and container deployment assets.

The current web interface is a lightweight, same-origin HTML/CSS/JavaScript
client served by FastAPI; it requires no separate Node build or external runtime
CDN. It is not yet a full editorial CMS or native mobile application. AI
features, Redis, message brokers, and microservices are intentionally out of scope.

## Quick start

Requirements: Python 3.11+, [uv](https://docs.astral.sh/uv/), and optionally
Podman/Docker with Compose.

```bash
uv sync --locked --extra dev
cp .env.example .env
make check
make migrate-up
uv run python -m chezaport.sports.seed
# Optional: load clearly labelled fictional fixtures/results for a walkthrough.
uv run python -m chezaport.sports.demo
make run
```

- Web dashboard: http://127.0.0.1:8000/
- API discovery: http://127.0.0.1:8000/api/v1/
- Swagger UI: http://127.0.0.1:8000/docs
- Liveness: http://127.0.0.1:8000/api/health/live
- Readiness: http://127.0.0.1:8000/api/health/ready

SQLite is the default local database. Alembic migrations are required before
using persistent data. The default sports seed is idempotent.

## Web dashboard

Open `http://127.0.0.1:8000/` after starting the API. The dashboard reads the
same `/api/v1` endpoints documented below and includes competition/season
selection, league standings, fixture/result filters, season scoring summaries,
team statistics with recent form, player career summaries, and team contribution
rankings. It is responsive and served from the
same origin, so a separate frontend server or CORS configuration is not needed
for the standard local setup. If the database has no competition records, load
approved provider data or the explicitly fictional demo dataset above.

### Advertising and sponsorship

The dashboard includes responsive Adsterra in-page placements (top, in-feed,
sidebar and footer) and an optional Google AdSense adapter. Ad delivery is
operator-controlled through `ADS_ENABLED` and `ADS_PROVIDER`. Adsterra fixed
in-page units do not use the AdSense CMP flag; AdSense remains gated on publisher
configuration and the required consent integration. Popunders, social bars,
interstitials, autoplay video and forced redirects remain disabled.

1xPartners affiliate offers are separate from display ads. Links are configured
per country and placement with `AFFILIATE_ENABLED=true` and the JSON
`AFFILIATE_CAMPAIGNS` map. Only country codes supplied by a trusted edge header
(`CF-IPCountry`, `CloudFront-Viewer-Country` or `X-Vercel-IP-Country`) are used;
unknown GEOs receive no affiliate offer. The redirect endpoint validates the
configured 1xPartners host and logs click events. Use a CDN/proxy that sets a
trusted country header in front of the Render service before enabling GEO-based
affiliate placements. Conversion and commission reporting remain in the partner
portal; application click logs are not a substitute for partner attribution.

The publisher ID may be configured independently of ad delivery so that
`/ads.txt` is published while ads remain disabled. Keep `ADS_ENABLED=false` and
`ADS_CONSENT_PLATFORM_READY=false` until Google has approved the site, ad units
are configured, and the required consent platform is integrated and verified.
Google requires a Google-certified CMP integrated with the IAB TCF for
personalized ads served to visitors in the EEA, UK, and Switzerland. The included
preference dialog is not a certified CMP and does not replace that integration.
Google classifies sports picks and gambling-affiliate pages as restricted
inventory; GRA approval does not override Google's publisher policies. Never
commit publisher account credentials or private API keys. The public
configuration endpoint is `GET /api/v1/monetization/ads`; the seller declaration
is served at `/ads.txt` when a valid AdSense publisher ID is configured.

Partner campaigns are stored as drafts and managed through admin-only endpoints:
`GET/POST /api/v1/admin/partner-campaigns`,
`POST /api/v1/admin/partner-campaigns/{id}/approve`, and
`PATCH /api/v1/admin/partner-campaigns/{id}/status`. Approval requires a GRA
advertisement approval reference, KFCB classification reference, and a
validity window. Records are not publicly delivered by this API: audience-age
verification, approved-creative matching, and public campaign delivery must be
implemented and verified before any regulated campaign is displayed. The
campaign table is intended for traceability and operational control, not as a
substitute for regulatory approval.

## Public API

All product endpoints are under `/api/v1`.

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/monetization/ads` | Public, non-secret advertising configuration |
| GET | `/sports` | Active sports |
| GET | `/competitions` | Competitions, optionally filtered by `sport_id` |
| GET | `/countries` | Countries and territories |
| GET | `/venues` | Stadiums and venues, filterable by country and name |
| GET | `/teams` | Teams, filterable by sport, country, competition, and season |
| GET | `/seasons` | Competition seasons and current-season filter |
| GET | `/players` | Player search by name, nationality, and position |
| GET | `/players/{player_id}` | Player profile and historical team registrations |
| GET | `/players/{player_id}/career` | Career totals and per-club competition/season records |
| GET | `/players/{player_id}/statistics` | Player event and appearance totals |
| GET | `/players/{player_id}/matches` | Paginated player match history |
| GET | `/teams/{team_id}/squad` | Team registrations active on a requested date |
| GET | `/teams/{team_id}/player-contributions` | Historical team player contribution rankings |
| GET | `/competitions/{competition_id}/player-leaderboard?season_id=...` | Competition player rankings |
| GET | `/fixtures` | Filtered fixtures with bounded pagination |
| GET | `/fixtures/{fixture_id}` | Match detail with competition, season, team, and venue context |
| GET | `/competitions/{competition_id}/statistics?season_id=...` | Scoring totals, averages, home/away outcomes, highest-scoring match |
| GET | `/competitions/{competition_id}/season-comparison` | Historical season scoring, league leaders, and highest-scoring matches |
| GET | `/teams/{team_id}/statistics?competition_id=...&season_id=...` | Team record, goals, clean sheets, home/away split, biggest win |
| GET | `/competitions/{competition_id}/standings?season_id=...` | 3-1-0 league table |
| GET | `/teams/{team_id}/form?competition_id=...&season_id=...` | Recent completed results |
| GET | `/teams/head-to-head?... ` | Completed meetings between two teams |
| GET | `/admin/users` | Admin-only, paginated user directory (no credential material) |
| PATCH | `/admin/users/{user_id}/role` | Admin-only role changes with last-admin protection |
| GET/POST | `/admin/partner-campaigns` | Admin-only partner campaign drafts and inventory |
| POST | `/admin/partner-campaigns/{id}/approve` | Record GRA approval, KFCB classification, and validity window |
| PATCH | `/admin/partner-campaigns/{id}/status` | Pause or expire a partner campaign |

Standings use points, goal difference, goals scored, then team name as tie-break
order. Only finished fixtures with both scores are counted. Squad membership is evaluated as of the requested date (or the current server
date when omitted); player profiles retain historical team registrations.
Fixture timestamps must be timezone-aware at ingestion boundaries.

## First-release access model

ChezaPort v1 is a public, read-only sports information and analytics product.
**Visitors do not create accounts and do not sign in.** Leave `JWT_SECRET_KEY`
unset for the first release. The optional identity and role-management code is
reserved for a later release and is not needed to browse the site or API.

Aggregate data freshness and data-quality summaries are public. Detailed
synchronization history, affected-record issue lists, reconciliation previews,
and explicit match-report cache bypasses require a sync-operator bearer token.
With visitor identity disabled, those operator routes fail closed; the public
dashboard does not expose internal operational diagnostics.

The provider API token is a server-side integration credential, not a ChezaPort
visitor account. Keep it in the ignored local `.env` file or a deployment secret;
never expose it in browser JavaScript or public API responses.

For hosts that need custom identity persistence or secret management, explicit
factory and validator injection remains supported:

```python
from chezaport.app import create_app
from chezaport.identity import (
    create_admin_token_validator,
    create_sqlalchemy_auth_application,
    create_sync_operator_token_validator,
)

# session_factory and JWT_SECRET come from the host's protected configuration.
app = create_app(
    auth_application_factory=lambda session: create_sqlalchemy_auth_application(
        session,
        secret_key=JWT_SECRET,
        access_token_lifetime=ACCESS_TOKEN_LIFETIME,
        refresh_token_lifetime=REFRESH_TOKEN_LIFETIME,
    ),
    sync_operator_token_validator=create_sync_operator_token_validator(
        session_factory, secret_key=JWT_SECRET
    ),
    admin_token_validator=create_admin_token_validator(session_factory, secret_key=JWT_SECRET),
)
```

The validator verifies signature, expiry, and access-token type, then reloads the
subject's persisted role. Unknown, deleted, expired, refresh, or malformed tokens
are denied. Newly registered accounts are never operators or administrators by default. The
administrator validator is a separate host-injected callback and checks the
current persisted `admin` role on every request. It protects `GET
/api/v1/admin/users` and `PATCH /api/v1/admin/users/{user_id}/role`; the latter
supports only `viewer`, `operator`, and `admin`, and prevents demotion of the
last administrator. The user-list response never exposes password hashes. The
trusted-shell role-management command remains the bootstrap/recovery path for
creating the first administrator. See [security guidance](docs/SECURITY.md) and the [identity observation runbook](docs/IDENTITY_OBSERVATION.md).

## Data providers

The domain and ingestion services are provider-neutral. A read-only upstream
football-data.org v4 adapter is implemented with normalized competition,
season, team, fixture, match-report, event, and player-participation data,
typed rate-limit/error handling, and mocked HTTP contract tests. The adapter is enabled when `FOOTBALL_DATA_API_TOKEN` is configured in a
protected runtime environment. `FOOTBALL_DATA_COMPETITION_CODES` controls the
competition catalogue imported by the application. No token is needed for
local development or CI. To obtain the provider token, the project owner should create an application
account on the official [football-data.org registration page](https://www.football-data.org/client/register).
The provider states that a key is issued after successful registration and is
restricted to the application it was registered for. Review the [API quickstart](https://www.football-data.org/documentation/quickstart),
[API reference](https://docs.football-data.org/general/v4/), and provider terms
before using the feed. A project owner/adult should manage the provider account
and any paid subscription.

Add the token to your ignored local `.env` file:

```dotenv
FOOTBALL_DATA_API_TOKEN=replace_with_the_private_token
FOOTBALL_DATA_COMPETITION_CODES=["PL","CL","PD","BL1","SA","FL1","DED","PPL","BSA","ELC","CLI"]
SPORTS_SYNC_ENABLED=true
SPORTS_SYNC_INTERVAL_SECONDS=900
```

The token is never committed or delivered to the browser. The provider's basic Free
tier lists fixtures, schedules, league tables, delayed scores, and a 10-requests-
per-minute limit. Detailed match reports, lineups, substitutions, scorers,
bookings/cards, and squads require a Deep Data entitlement. Live scores also
require a plan that explicitly includes live-score access. Do not label delayed
scores as real-time. Confirm data entitlement, commercial display/redistribution,
and attribution rights for the exact competitions before public launch.

After verifying the provider's terms for the intended use, run a one-shot,
idempotent local sync with:

```bash
uv run python -m chezaport.sports.sync --competition PL --since 2026-08-01
```

The command syncs the configured competition catalogue, seasons, teams, and
fixtures in one transaction; it aborts rather than committing partial ingestion
if a record fails. When a provider token is configured, the application starts a supervised
background synchronization task during startup. It imports the configured
competition catalogue, current seasons, teams, historical results, and
scheduled fixtures without blocking the web server from becoming ready. It
then refreshes fixture records every 15 minutes by default. Configure
`SPORTS_SYNC_ENABLED=false` to disable it or change
`SPORTS_SYNC_INTERVAL_SECONDS` (minimum 300 seconds). The provider requires
`dateFrom` and `dateTo` together; each refresh includes the preceding seven
days through one year ahead so corrections and upcoming fixtures are captured.
The dashboard refreshes its view every 30 seconds; actual freshness remains
bounded by provider quotas and update cadence. The CLI watch mode remains
available for local development and standalone worker deployments.

For a one-off refresh after the initial catalogue import, run
`uv run python -m chezaport.sports.sync --fixtures-only`. The provider documents
a free-plan limit of 10 calls per minute and restricted competition/resource
coverage; check the current
[API quickstart](https://www.football-data.org/documentation/quickstart) and
[API policies](https://docs.football-data.org/general/v4/policies.html) before
scheduling synchronization. Public display, attribution, caching, and
redistribution rights must be confirmed for the intended use before production
publication. Provider credentials belong in protected runtime environment
variables, never in Git or chat. See the provider decisions in `docs/decisions/`.

## Local PostgreSQL integration

The Compose development stack runs PostgreSQL internally and does not bind
host port 5432:

```bash
make docker-up
docker compose -f docker/compose.yml exec -T api alembic upgrade head
docker compose -f docker/compose.yml exec -T api python -m chezaport.sports.seed
make docker-down
```

The disposable end-to-end smoke test builds the image, starts PostgreSQL and the
API, checks liveness/readiness, applies migrations, and removes its test volume:

```bash
make docker-test
```

## Staging deployment

Staging requires a dedicated PostgreSQL database and protected deployment
environment variables. It deliberately uses production-like validation, JSON
logs, and no debug mode.

```bash
export DATABASE_URL='postgresql+asyncpg://USER:PASSWORD@HOST:5432/chezaport_staging'
export APP_PORT=8001
export CORS_ORIGINS='["https://staging.example.com"]'
make docker-staging
```

The service binds to loopback only. Put it behind a TLS-terminating reverse
proxy or managed ingress. Use a separate staging database; never point staging
at production data.

## Managed Render deployment

A production Render Blueprint is provided at [`render.yaml`](render.yaml). It provisions the public dashboard/API, an isolated provider-sync worker, and managed PostgreSQL. Follow the [Render production runbook](docs/deployment/render.md) for provisioning, secret configuration, release verification, backups, and rollback. The blueprint does not enable visitor authentication.

## Production deployment

```bash
export DATABASE_URL='postgresql+asyncpg://USER:PASSWORD@HOST:5432/chezaport'
export APP_PORT=8000
export CORS_ORIGINS='["https://app.example.com"]'
make docker-prod
```

The production script validates Compose configuration, builds the locked
non-root image, runs Alembic as a one-shot migration, starts the API, and waits
for readiness. The container is bound to loopback so a separately managed TLS
proxy/ingress can expose HTTPS. Store secrets in the host's secret manager or
deployment environment, not in a committed file.

Before public production traffic, configure TLS, strict CORS, database network
allowlists, automated encrypted backups and restore drills, monitoring/alerting,
edge rate limiting, and an operational rollback procedure. Database migrations
must be reviewed for backward compatibility before rolling out multiple API
replicas.

## Quality gates

```bash
uv run ruff format --check .
uv run ruff check .
uv run mypy src
uv run pytest
make audit
```

PostgreSQL integration tests run when `TEST_DATABASE_URL` is configured. The
local SQLite suite does not replace PostgreSQL migration/transaction testing.


### Synthetic demonstration dataset

A deterministic, explicitly fictional football dataset can be loaded without a
provider token:

```bash
uv run alembic upgrade head
uv run python -m chezaport.sports.demo
```

It creates the `Synthetic Demonstration League (Fictional Data)` competition,
one `DEMO-2025` season, four fictional teams, and six completed fixtures. The
command is idempotent and does not modify existing records. It is separate
from provider synchronization and does not represent real-world results.

### Operator synchronization monitoring

The read-only endpoints `GET /api/v1/ops/sync-runs` and
`GET /api/v1/ops/sync-freshness` are public in v1 so the dashboard can show
provider freshness without requiring visitor accounts. They expose only
non-secret run metadata; they do not provide a public sync trigger or reveal
provider credentials.


Role provisioning is a trusted-shell operation: `uv run python -m chezaport.identity.manage_roles --identifier user@example.com --role operator` (or `admin`). It requires direct access to the configured database and is not exposed as public self-service registration.
