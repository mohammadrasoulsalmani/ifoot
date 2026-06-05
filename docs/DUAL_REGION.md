# Dual Region Architecture — IR vs GLOBAL

## Overview

Footino runs **two isolated product lines** in one codebase:

| | 🇮🇷 IR (Internal) | 🌍 GLOBAL (International) |
|---|---|---|
| **Language** | Persian (`fa`) | English (`en`) |
| **Currency** | IRR | SOL (Solana) |
| **Payment** | Bot-managed (fiat/manual) | Smart contract on-chain |
| **Platform fee** | 10% | 12% |
| **Prize pool** | 90% | 88% |
| **Winners** | Top 3 (50/30/20) | Top 10 (transparent split) |
| **Referral** | 3% of platform fee | None |
| **Bot** | Telegram + Bale | Telegram (English) |

## Data Isolation

- `users.region` = `IR` | `GLOBAL`
- `stages.region` filters all listings
- `tournaments.region` scopes competitions
- IR users cannot `/join` GLOBAL stages via fiat
- GLOBAL users link Solana wallet via `/wallet`

## Management

### Admin scopes
- `POST /api/v1/admin/auth/login` with `region_scope`: `IR`, `GLOBAL`, or `ALL`
- JWT admin token includes region scope
- Audit log tracks all admin actions per region

### Creating stages
```json
POST /api/v1/stages
{
  "name": "Group Stage",
  "name_en": "Group Stage",
  "region": "GLOBAL",
  "entry_fee": 0,
  "entry_fee_lamports": 100000000,
  "ends_at": "2026-07-15T00:00:00"
}
```

## User Flow

### IR
`/start` → `/region` (IR) → `/profile` → `/join` → `/predict` → `/live`

### GLOBAL
`/start` → `/region` (GLOBAL) → `/wallet <pubkey>` → on-chain `enter_stage` → `/predict` → `/live`

## Bot Commands

| Command | IR | GLOBAL |
|---------|----|--------|
| `/region` | ✅ | ✅ |
| `/wallet` | — | ✅ |
| `/join` | ✅ fiat | ❌ use contract |
| `/pay` | ✅ | ❌ |
| `/live` | ✅ IRR pool | ✅ SOL pool |
| Inline keyboard | Persian | English |

## Web Pages (view only)

- `/u/live/{stage_id}` — SSE stream at `/api/v1/u/live/{id}/stream`
- Token from bot, region-aware prize display

## Files

- `app/models/region.py` — config constants
- `app/services/i18n/messages.py` — bilingual strings
- `app/api/routes/global.py` — GLOBAL API
- `app/services/solana/service.py` — RPC + finalize builder
- `contracts/footino/` — Anchor program
