"""Solana smart contract integration layer."""

import hashlib
import json
from dataclasses import dataclass

import httpx

from app.core.config import get_settings
from app.models.region import GLOBAL_TOP10_SPLITS
from app.services.prize import lamports_to_sol

PLATFORM_FEE_BPS = 1200  # 12%
POOL_BPS = 8800  # 88%


@dataclass
class PoolState:
    stage_seed: str
    pool_vault: str
    pool_lamports: int
    pool_sol: float
    platform_collected_lamports: int
    platform_collected_sol: float
    participant_count: int
    on_chain_status: str


@dataclass
class FinalizePayload:
    stage_id: str
    stage_seed: str
    winners: list[dict]
    total_pool_lamports: int
    splits: dict[int, float]


class SolanaService:
    def __init__(self):
        self.settings = get_settings()

    async def get_pool_state(self, stage) -> PoolState:
        if stage.pool_vault_pubkey and self.settings.SOLANA_RPC_URL:
            lamports = await self._get_balance(stage.pool_vault_pubkey)
        else:
            lamports = int(stage.prize_pool or 0) if stage.region == "GLOBAL" else 0

        return PoolState(
            stage_seed=stage.solana_stage_seed or stage.id[:8],
            pool_vault=stage.pool_vault_pubkey or "pending",
            pool_lamports=lamports,
            pool_sol=lamports_to_sol(lamports),
            platform_collected_lamports=0,
            platform_collected_sol=0.0,
            participant_count=0,
            on_chain_status=stage.on_chain_status or "off_chain",
        )

    async def _get_balance(self, pubkey: str) -> int:
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.post(
                    self.settings.SOLANA_RPC_URL,
                    json={
                        "jsonrpc": "2.0",
                        "id": 1,
                        "method": "getBalance",
                        "params": [pubkey],
                    },
                )
                data = resp.json()
                return data.get("result", {}).get("value", 0)
        except Exception:
            return 0

    def build_finalize_payload(self, stage, payouts: list[dict]) -> FinalizePayload:
        winners = []
        for p in payouts:
            if not p.get("solana_wallet"):
                raise ValueError(f"Rank {p['rank']} has no verified Solana wallet")
            winners.append(
                {
                    "rank": p["rank"],
                    "wallet": p["solana_wallet"],
                    "amount_lamports": sol_to_lamports_from_amount(p["prize_amount"]),
                    "percent": p.get("prize_percent", GLOBAL_TOP10_SPLITS.get(p["rank"], 0)),
                }
            )
        total = sum(w["amount_lamports"] for w in winners)
        return FinalizePayload(
            stage_id=stage.id,
            stage_seed=stage.solana_stage_seed or stage.id[:8],
            winners=winners,
            total_pool_lamports=total,
            splits=GLOBAL_TOP10_SPLITS,
        )

    def build_finalize_transaction_stub(self, payload: FinalizePayload) -> dict:
        """Returns instruction data for oracle to sign on-chain finalize_stage."""
        return {
            "program_id": self.settings.SOLANA_PROGRAM_ID,
            "instruction": "finalize_stage",
            "stage_seed": payload.stage_seed,
            "winners": [w["wallet"] for w in payload.winners],
            "amounts_lamports": [w["amount_lamports"] for w in payload.winners],
            "splits_bps": [int(GLOBAL_TOP10_SPLITS[r] * 100) for r in range(1, 11)],
            "transparency_hash": self._transparency_hash(payload),
        }

    def _transparency_hash(self, payload: FinalizePayload) -> str:
        raw = json.dumps(
            {"stage": payload.stage_seed, "winners": payload.winners},
            sort_keys=True,
        )
        return hashlib.sha256(raw.encode()).hexdigest()

    def validate_pubkey(self, pubkey: str) -> bool:
        if not pubkey or len(pubkey) < 32 or len(pubkey) > 44:
            return False
        import base58
        try:
            base58.b58decode(pubkey)
            return True
        except Exception:
            return False

    def compute_entry_split(self, entry_lamports: int) -> tuple[int, int]:
        platform = (entry_lamports * PLATFORM_FEE_BPS) // 10000
        pool = entry_lamports - platform
        return platform, pool


def sol_to_lamports_from_amount(amount: float) -> int:
    return int(amount * 1_000_000_000)


solana_service = SolanaService()
