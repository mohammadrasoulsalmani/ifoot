# Football Prediction Platform — System Analysis

## 1. Executive Summary

A **stage-based football prediction platform** where users pay per tournament stage (Group, Round of 16, etc.), submit match predictions before kickoff, earn points from a transparent scoring system, and compete for a prize pool funded by entry fees.

**Primary channels:** Telegram Bot, Bale Bot  
**Backend:** Python FastAPI + PostgreSQL  
**Admin:** REST API + optional React dashboard

---

## 2. Architecture

```
┌─────────────────┐     ┌─────────────────┐
│  Telegram Bot   │     │    Bale Bot     │
│   (aiogram)     │     │  (Bale API)     │
└────────┬────────┘     └────────┬────────┘
         │                       │
         └───────────┬───────────┘
                     │ HTTP / shared services
              ┌──────▼──────┐
              │  FastAPI    │
              │  Backend    │
              └──────┬──────┘
         ┌───────────┼───────────┐
         │           │           │
    ┌────▼────┐ ┌────▼────┐ ┌────▼────┐
    │PostgreSQL│ │  Redis  │ │ Admin   │
    │         │ │ (cache) │ │Dashboard│
    └─────────┘ └─────────┘ └─────────┘
```

### Component Responsibilities

| Layer | Role |
|-------|------|
| **Bot layer** | Registration, stage selection, payments, prediction input, leaderboard display |
| **API layer** | Business rules, admin CRUD, webhooks, bot backend |
| **Service layer** | Scoring, ranking, prize math, referral commission |
| **Database** | Users, stages, matches, predictions, payments, participants |

### Key Design Principles

1. **Stage isolation** — Each stage has its own fee, pool, participants, and winners.
2. **Payment-gated access** — Predictions only after confirmed payment.
3. **Transparent scoring** — Points computed deterministically from match results.
4. **Single source of truth** — Bots call the same services as the admin API.

---

## 3. Database Schema

### Entity Relationship Overview

```
User ──┬── Prediction ── Match ── Stage
       ├── Payment ────────────── Stage
       ├── StageParticipant ───── Stage
       └── Referral (referrer → referred user)

Stage ── Match (1:N)
Stage ── StageParticipant (1:N)  ← acts as leaderboard row
```

### Tables

#### `users`
| Column | Type | Notes |
|--------|------|-------|
| id | UUID PK | Internal ID |
| telegram_id | BIGINT UNIQUE | Nullable — Telegram users |
| bale_id | VARCHAR UNIQUE | Nullable — Bale users |
| username | VARCHAR | Display handle |
| full_name | VARCHAR | From bot profile |
| referral_code | VARCHAR UNIQUE | Auto-generated invite code |
| referred_by | FK → users.id | Who invited this user |
| created_at | TIMESTAMP | Registration time |

#### `stages`
| Column | Type | Notes |
|--------|------|-------|
| id | UUID PK | |
| name | VARCHAR | e.g. "Group Stage", "Round of 16" |
| entry_fee | DECIMAL | Fee in local currency |
| prize_pool | DECIMAL | 90% of collected fees (computed) |
| total_collected | DECIMAL | Sum of confirmed payments |
| status | ENUM | open → running → closed → finished |

#### `matches`
| Column | Type | Notes |
|--------|------|-------|
| id | UUID PK | |
| stage_id | FK | Parent stage |
| team_a, team_b | VARCHAR | Team names |
| match_time | TIMESTAMP | Prediction deadline = match_time |
| result_team_a/b | INT | Set by admin after match |
| status | VARCHAR | upcoming / live / finished |

#### `predictions`
| Column | Type | Notes |
|--------|------|-------|
| id | UUID PK | |
| user_id, match_id | FK | One prediction per user per match |
| predicted_team_a/b | INT | User's score guess |
| points | INT | Calculated after match finishes |
| status | VARCHAR | pending / scored / missed |

#### `payments`
| Column | Type | Notes |
|--------|------|-------|
| id | UUID PK | |
| user_id, stage_id | FK | |
| amount | DECIMAL | Should match stage entry_fee |
| method | VARCHAR | card_transfer, etc. |
| status | VARCHAR | pending → confirmed / rejected |

#### `stage_participants`
| Column | Type | Notes |
|--------|------|-------|
| id | UUID PK | |
| user_id, stage_id | FK | Unique pair |
| paid | BOOLEAN | True after payment confirmed |
| total_points | INT | Cached leaderboard score |

#### `referrals`
| Column | Type | Notes |
|--------|------|-------|
| id | UUID PK | |
| referrer_id | FK → users | Who earns commission |
| referred_user_id | FK → users | Invited user |
| commission_amount | DECIMAL | Accumulated from referred payments |

> **Note:** A separate `leaderboard` table from the spec is modeled as `stage_participants.total_points` — simpler and avoids sync issues.

---

## 4. Business Logic

### 4.1 Scoring Rules

Evaluated **after** a match is marked finished:

| Outcome | Points |
|---------|--------|
| Exact score match | **+120** |
| Correct winner (or draw) | **+60** |
| Correct goal difference | **+80** |
| Incorrect prediction | **-20** |
| No prediction submitted | **0** |

**Priority:** Exact score is checked first. Winner and goal-difference bonuses are **not stacked** — highest applicable single rule wins (exact > goal diff > winner > wrong).

**Goal difference:** `|result_a - result_b|` vs `|predicted_a - predicted_b|`.

**Winner logic:**
- Draw: both scores equal
- Team A wins: `result_a > result_b`
- Team B wins: `result_a < result_b`

### 4.2 Prediction Locking

- Predictions accepted only if:
  1. User is a paid participant for the match's stage
  2. Current time < `match.match_time`
  3. Match status is `upcoming`
- One prediction per user per match (upsert before deadline)

### 4.3 Leaderboard

```
total_points(user, stage) = SUM(predictions.points)
                            WHERE predictions.match.stage_id = stage
                            AND predictions.user_id = user
```

Sorted descending. Ties broken by earlier registration (optional).

### 4.4 Revenue & Prize Distribution

**On each confirmed payment:**

```
total_collected  += amount
prize_pool       = total_collected × 90%
platform_fee     = total_collected × 10%
referral_cut     = platform_fee × 3%  (if user has referrer)
```

**Example — 100M collected:**

| Bucket | Amount |
|--------|--------|
| Prize pool (90%) | 90M |
| Platform fee (10%) | 10M |
| Referral rewards (3% of fee) | 0.3M per referred paying user |
| Net platform revenue | ~9.7M per referred user |

**Stage finish — top 3:**

| Rank | Share of prize_pool |
|------|---------------------|
| 1st | 50% |
| 2nd | 30% |
| 3rd | 20% |

### 4.5 Payment Flow

```
User requests entry → Payment created (pending)
    → User sends proof / admin verifies
    → Payment confirmed
    → StageParticipant.paid = true
    → Stage totals updated
    → Referral commission credited (if applicable)
```

---

## 5. User Journey

```mermaid
sequenceDiagram
    participant U as User
    participant B as Bot
    participant API as FastAPI
    participant DB as PostgreSQL

    U->>B: /start ref_CODE
    B->>API: Register user
    API->>DB: Create user + referral link

    U->>B: Join stage
    B->>API: Create payment
    U->>B: Submit payment proof
    Admin->>API: Confirm payment

    U->>B: Predict match (2-1)
    B->>API: Save prediction

    Admin->>API: Set match result
    API->>API: Score all predictions
    API->>DB: Update leaderboard

    Admin->>API: Finish stage
    API->>API: Calculate prizes
    U->>B: View rank & winnings
```

---

## 6. API Surface (Implemented)

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/health` | Health check |
| POST | `/users/register` | Bot registration |
| GET | `/users/{id}` | User profile |
| GET | `/stages` | List stages |
| POST | `/stages` | Admin: create stage |
| GET | `/stages/{id}/matches` | Matches in stage |
| POST | `/matches` | Admin: create match |
| PATCH | `/matches/{id}/result` | Admin: set result + score |
| POST | `/predictions` | Submit prediction |
| POST | `/payments` | Request payment |
| PATCH | `/payments/{id}/confirm` | Admin: confirm |
| GET | `/stages/{id}/leaderboard` | Rankings |
| POST | `/stages/{id}/finish` | Admin: distribute prizes |

---

## 7. Bot Commands

| Command | Action |
|---------|--------|
| `/start [code]` | Register + optional referral |
| `/stages` | List open stages |
| `/join <stage>` | Start payment flow |
| `/predict` | Pick match and enter score |
| `/mypredictions` | View submitted predictions |
| `/leaderboard [stage]` | Stage rankings |
| `/referral` | Get invite link |
| `/help` | Command list |

---

## 8. Technology Stack

| Component | Choice | Rationale |
|-----------|--------|-----------|
| Backend | FastAPI | Async, OpenAPI, type hints |
| ORM | SQLAlchemy 2.0 | Async PostgreSQL support |
| DB | PostgreSQL | Relational integrity, JSON if needed later |
| Cache | Redis | Leaderboard cache (optional phase 2) |
| Telegram | aiogram 3 | Modern async bot framework |
| Bale | aiogram-compatible API | Same handler patterns |
| Admin UI | React (future) | API-first for now |

---

## 9. Risks & Mitigations

| Risk | Mitigation |
|------|------------|
| Gambling regulation | Position as skill-based competition; legal review per jurisdiction |
| Payment fraud | Manual admin confirmation initially; receipt verification |
| Trust | Public leaderboard, published scoring rules |
| Scale | Stage isolation; async scoring; Redis cache for leaderboards |

---

## 10. Implementation Status

| Module | Status |
|--------|--------|
| Database models | ✅ Done |
| Scoring service | ✅ Done |
| Leaderboard service | ✅ Done |
| Prize distribution | ✅ Done |
| Payment + referral | ✅ Done |
| FastAPI routes | ✅ Done |
| Telegram bot | ✅ Done |
| Bale bot | ✅ Done |
| Admin dashboard UI | ✅ Done (`/admin`) |
| Automated payments | ✅ Done (mock gateway + webhook) |
| Redis caching | ✅ Done (leaderboard) |
| Multi-tournament | ✅ Done |
| Private stages | ✅ Done |
| Push notifications | ✅ Done (scheduler) |
| Alembic migrations | ✅ Done |
| User dashboard API | ✅ Done |
| Payout records | ✅ Done |

---

## 11. Future Roadmap

1. Production payment gateway (Zarinpal live mode)
2. Full React admin (extend `dashboard/` components)
3. Mobile app consuming same API
4. Multi-language bot messages
