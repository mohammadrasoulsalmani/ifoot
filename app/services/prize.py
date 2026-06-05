"""Prize distribution — region-aware: IR top-3, GLOBAL top-10."""

from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.payout import Payout
from app.models.stage import Stage
from app.models.region import Region, IR_TOP3_SPLITS, GLOBAL_TOP10_SPLITS, REGION_CONFIG
from app.services.leaderboard import get_leaderboard


def get_region_config(region: str) -> dict:
    return REGION_CONFIG.get(Region(region), REGION_CONFIG[Region.IR])


def get_prize_splits(region: str) -> dict[int, float]:
    if region == Region.GLOBAL.value:
        return GLOBAL_TOP10_SPLITS
    return IR_TOP3_SPLITS


def calculate_prize_pool(total_collected: Decimal, region: str = "IR") -> Decimal:
    cfg = get_region_config(region)
    pct = Decimal(cfg["prize_percent"]) / Decimal(100)
    return (total_collected * pct).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def calculate_platform_fee(total_collected: Decimal, region: str = "IR") -> Decimal:
    cfg = get_region_config(region)
    pct = Decimal(cfg["platform_fee_percent"]) / Decimal(100)
    return (total_collected * pct).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def calculate_referral_commission(platform_fee: Decimal, region: str = "IR") -> Decimal:
    if region == Region.GLOBAL.value:
        return Decimal("0")
    from app.core.config import get_settings
    settings = get_settings()
    pct = Decimal(settings.REFERRAL_COMMISSION_PERCENT) / Decimal(100)
    return (platform_fee * pct).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def lamports_to_sol(lamports: int) -> float:
    return lamports / 1_000_000_000


def sol_to_lamports(sol: float) -> int:
    return int(sol * 1_000_000_000)


async def distribute_prizes(session: AsyncSession, stage_id: str) -> list[dict]:
    stage = await session.get(Stage, stage_id)
    if not stage:
        raise ValueError("Stage not found")

    region = stage.region or "IR"
    splits = get_prize_splits(region)
    limit = max(splits.keys())

    leaderboard = await get_leaderboard(session, stage_id, limit=limit, use_cache=False)
    pool = Decimal(str(stage.prize_pool or 0))
    payouts = []

    for entry in leaderboard:
        rank = entry["rank"]
        if rank not in splits:
            break
        pct = Decimal(str(splits[rank])) / Decimal(100)
        amount = (pool * pct).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        payout = Payout(
            user_id=entry["user_id"],
            stage_id=stage_id,
            rank=rank,
            amount=amount,
            status="pending_onchain" if region == Region.GLOBAL.value else "pending",
        )
        session.add(payout)
        item = {
            "rank": rank,
            "user_id": entry["user_id"],
            "username": entry["username"],
            "total_points": entry["total_points"],
            "prize_amount": float(amount),
            "prize_percent": splits[rank],
            "region": region,
        }
        if region == Region.GLOBAL.value:
            from sqlalchemy import select
            from app.models.crypto_wallet import CryptoWallet
            wallet = await session.execute(
                select(CryptoWallet).where(
                    CryptoWallet.user_id == entry["user_id"],
                    CryptoWallet.verified.is_(True),
                )
            )
            w = wallet.scalar_one_or_none()
            item["solana_wallet"] = w.pubkey if w else None
        payouts.append(item)

    await session.flush()
    return payouts
