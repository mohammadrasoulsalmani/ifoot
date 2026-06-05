# Solana Smart Contract — Footino Prize Pool

## Chain
**Solana** (devnet → mainnet)

## Program
`contracts/footino/programs/footino/src/lib.rs` (Anchor 0.30)

## Money Flow

```
User enter_stage(entry_fee)
        │
        ├── 12% ──► Platform Treasury (contract owner)
        │
        └── 88% ──► Prize Pool Vault (PDA per stage)
                        │
                        │ finalize_stage (after ends_at)
                        ▼
                 Top 10 wallets (automatic)
```

## Transparent Top-10 Split (100% of pool)

| Rank | Share |
|------|-------|
| 1 | 20% |
| 2 | 15% |
| 3 | 12% |
| 4 | 10% |
| 5 | 8% |
| 6 | 8% |
| 7 | 7% |
| 8 | 7% |
| 9 | 6% |
| 10 | 7% |

On-chain weights in `RANK_WEIGHTS_BPS` (basis points, sum = 10000).

## Instructions

| Instruction | Signer | Description |
|-------------|--------|-------------|
| `initialize_platform` | Authority | Set treasury + fee (1200 bps = 12%) |
| `create_stage` | Authority | New stage PDA with entry fee + end time |
| `enter_stage` | User | Pay entry → 12% treasury + 88% pool |
| `finalize_stage` | Authority (oracle) | Distribute pool to 10 winner pubkeys |

## PDAs

- Platform: `seeds = ["platform"]`
- Stage: `seeds = ["stage", platform, stage_index]`
- Pool vault: `seeds = ["pool", stage]`

## Backend Oracle Flow

1. Admin finishes stage off-chain scoring
2. `POST /api/v1/global/stages/{id}/finalize`
3. Backend returns `solana_transaction` stub with:
   - 10 winner wallets (from linked `crypto_wallets`)
   - `transparency_hash` (SHA256 of winner list)
4. Oracle wallet signs `finalize_stage` on Solana
5. Store `finalized_tx` on stage record

## Deploy (manual — no DevOps automation)

```bash
cd contracts/footino
anchor build
anchor deploy --provider.cluster devnet
```

Set in `.env`:
```
SOLANA_PROGRAM_ID=<deployed_program_id>
SOLANA_RPC_URL=https://api.devnet.solana.com
SOLANA_TREASURY_PUBKEY=<treasury_wallet>
```

## Security

- Only platform authority can `create_stage` and `finalize_stage`
- Users can only `enter_stage` before `ends_at`
- Pool vault is PDA — no private key
- Remainder lamports after distribution → treasury
- Backend validates all 10 winners have verified wallets before finalize

## Transparency

- All splits hardcoded in contract (`RANK_WEIGHTS_BPS`)
- Platform fee hardcoded (`PLATFORM_FEE_BPS = 1200`)
- Pool balance queryable via RPC (`getBalance` on pool vault)
- `transparency_hash` logged in audit trail
