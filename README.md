# Football Prediction Platform (Footino)

Complete stage-based football prediction system for **Telegram** and **Bale** bots.

## Features

- Multi-tournament / multi-league support
- Stage isolation with independent prize pools
- Transparent scoring engine
- Payment gateway (mock + webhook) + manual confirmation
- Referral commission system
- Private stages with invite codes
- Redis leaderboard caching
- Match deadline Telegram notifications
- Admin web dashboard at `/admin`
- React dashboard source in `dashboard/`
- User dashboard API
- Alembic database migrations

## Quick Start

```bash
cd footino
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

### Database

**Option A — Auto create (dev):**
Tables are created on startup via SQLAlchemy.

**Option B — Alembic migrations:**
```bash
alembic upgrade head
```

### Seed demo data
```bash
python scripts/seed.py
```

### Run all services

```bash
# API + Admin Dashboard
uvicorn app.main:app --reload --port 8000

# Telegram bot
python -m app.bots.telegram.bot

# Bale bot
python -m app.bots.bale.bot
```

- API docs: http://localhost:8000/docs
- Admin dashboard: http://localhost:8000/admin
- Health: http://localhost:8000/health

### React Dashboard (optional build)

```bash
cd dashboard
npm install
npm run dev        # dev server with proxy
npm run build      # outputs to app/static/admin-react
```

## User Pages (View Only — Bot is Primary)

All user pages require a **secure token** issued by the bot (2-hour expiry).

| Bot Command | Page | Purpose |
|-------------|------|---------|
| `/live` or `/جایزه` | `/u/live/{stage_id}` | Live top 50 + real-time prize pool |
| `/me` or `/من` | `/u/me` | Your rank, points, estimated prize |
| `/profile` or `/پروفایل` | `/u/profile` | Complete display name & phone |
| `/links` or `/لینک` | — | All secure links at once |

**Security:**
- JWT tokens signed with `SECRET_KEY`
- Rate limiting (60 req/min)
- Security headers (CSP, X-Frame-Options, etc.)
- Masked usernames on public live board
- No payment on web — payments only via bot

## Bot Commands (Persian)

| Command | Description |
|---------|-------------|
| `/start [code]` | Register with optional referral |
| `/stages` | List open stages |
| `/join <id> [invite]` | Request stage entry |
| `/pay <id> [invite]` | Online gateway payment |
| `/predict` | List/submit predictions |
| `/mypredictions` | View your predictions |
| `/leaderboard` | Stage rankings |
| `/live` / `/جایزه` | Live top 50 + prize link |
| `/me` / `/من` | Personal stats link |
| `/profile` / `/پروفایل` | Profile completion |
| `/links` / `/لینک` | All secure page links |
| `/referral` | Get invite link |
| `/help` | Help |

## Admin Workflow

1. Login at `/admin` with your Telegram ID (must be in `ADMIN_IDS`)
2. Create tournament → Create stages → Add matches
3. Confirm pending payments (or users pay via gateway)
4. Set match results → auto-scores predictions
5. Finish stage → distributes prizes (50/30/20)

## API Highlights

| Endpoint | Description |
|----------|-------------|
| `POST /api/v1/tournaments` | Create tournament |
| `POST /api/v1/stages` | Create stage |
| `POST /api/v1/payments/initiate` | Gateway payment |
| `GET /api/v1/payments/gateway/callback` | Payment webhook |
| `GET /api/v1/users/{id}/dashboard` | User stats |
| `GET /api/v1/admin/stats` | Admin overview |

Admin routes require header: `X-Admin-Id: <telegram_id>`

## Business Rules

| Rule | Value |
|------|-------|
| Exact score | +120 pts |
| Signed goal difference | +80 pts |
| Correct winner | +60 pts |
| Wrong | -20 pts |
| Prize pool | 90% of fees |
| Platform fee | 10% |
| Referral | 3% of platform fee |

## Project Structure

```
app/
├── api/routes/       # REST endpoints
├── bots/             # Telegram + Bale
├── core/             # Config, DB, Redis
├── models/           # SQLAlchemy models
├── services/         # Business logic
├── static/admin/     # Built-in admin UI
└── main.py
alembic/              # DB migrations
dashboard/            # React admin source
docs/ANALYSIS.md      # Full system analysis
scripts/seed.py       # Demo data
tests/                # Unit tests
```

## Tests

```bash
python -m pytest tests/ -v
```

## Documentation

See [docs/ANALYSIS.md](docs/ANALYSIS.md) for architecture, schema, and flows.
