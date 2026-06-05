from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_session, verify_admin_jwt
from app.core.rate_limit import check_rate_limit
from app.core.config import get_settings
from app.models.stage import Stage
from app.models.user import User
from app.models.crypto_wallet import CryptoWallet, CryptoEntry
from app.models.participant import StageParticipant
from app.models.region import Region, REGION_CONFIG, GLOBAL_TOP10_SPLITS
from app.services.solana.service import solana_service
from app.services.prize import distribute_prizes, lamports_to_sol
from app.services.audit import log_action

router = APIRouter(prefix="/global", tags=["global"])


class WalletLink(BaseModel):
    user_id: str
    pubkey: str = Field(min_length=32, max_length=44)


class RecordEntry(BaseModel):
    user_id: str
    stage_id: str
    tx_signature: str
    amount_lamports: int = Field(gt=0)


@router.get("/config")
async def global_config():
    cfg = REGION_CONFIG[Region.GLOBAL]
    return {
        "region": "GLOBAL",
        "chain": "solana",
        "platform_fee_percent": cfg["platform_fee_percent"],
        "prize_percent": cfg["prize_percent"],
        "top_winners": cfg["top_winners"],
        "program_id": get_settings().SOLANA_PROGRAM_ID,
        "prize_splits": {str(k): v for k, v in GLOBAL_TOP10_SPLITS.items()},
    }


@router.get("/stages")
async def list_global_stages(session: AsyncSession = Depends(get_session)):
    result = await session.execute(
        select(Stage).where(Stage.region == "GLOBAL").order_by(Stage.created_at.desc())
    )
    stages = result.scalars().all()
    out = []
    for s in stages:
        pool = await solana_service.get_pool_state(s)
        out.append(
            {
                "id": s.id,
                "name": s.name_en or s.name,
                "status": s.status,
                "entry_fee_lamports": s.entry_fee_lamports,
                "entry_fee_sol": lamports_to_sol(int(s.entry_fee_lamports or 0)),
                "pool_sol": pool.pool_sol,
                "pool_vault": s.pool_vault_pubkey,
                "on_chain_status": s.on_chain_status,
                "ends_at": s.ends_at.isoformat() if s.ends_at else None,
            }
        )
    return out


@router.get("/stages/{stage_id}/pool")
async def stage_pool(stage_id: str, session: AsyncSession = Depends(get_session)):
    stage = await session.get(Stage, stage_id)
    if not stage or stage.region != "GLOBAL":
        raise HTTPException(status_code=404, detail="Global stage not found")
    pool = await solana_service.get_pool_state(stage)
    cfg = REGION_CONFIG[Region.GLOBAL]
    return {
        "stage_id": stage.id,
        "name": stage.name_en or stage.name,
        "pool_lamports": pool.pool_lamports,
        "pool_sol": pool.pool_sol,
        "pool_vault": pool.pool_vault_pubkey,
        "platform_fee_percent": cfg["platform_fee_percent"],
        "prize_percent": cfg["prize_percent"],
        "on_chain_status": pool.on_chain_status,
        "transparency": {
            "contract": get_settings().SOLANA_PROGRAM_ID,
            "splits_top10": GLOBAL_TOP10_SPLITS,
        },
    }


@router.post("/wallet")
async def link_wallet(data: WalletLink, session: AsyncSession = Depends(get_session)):
    if not solana_service.validate_pubkey(data.pubkey):
        raise HTTPException(status_code=400, detail="Invalid Solana public key")
    user = await session.get(User, data.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    existing = await session.execute(
        select(CryptoWallet).where(CryptoWallet.user_id == data.user_id, CryptoWallet.chain == "solana")
    )
    wallet = existing.scalar_one_or_none()
    if wallet:
        wallet.pubkey = data.pubkey
        wallet.verified = True
        wallet.verified_at = datetime.utcnow()
    else:
        wallet = CryptoWallet(
            user_id=data.user_id,
            pubkey=data.pubkey,
            verified=True,
            verified_at=datetime.utcnow(),
        )
        session.add(wallet)
    user.region = "GLOBAL"
    user.locale = "en"
    await session.commit()
    return {"status": "ok", "pubkey": data.pubkey, "region": "GLOBAL"}


@router.post("/entries")
async def record_onchain_entry(data: RecordEntry, session: AsyncSession = Depends(get_session)):
    stage = await session.get(Stage, data.stage_id)
    if not stage or stage.region != "GLOBAL":
        raise HTTPException(status_code=404, detail="Global stage not found")

    dup = await session.execute(
        select(CryptoEntry).where(CryptoEntry.tx_signature == data.tx_signature)
    )
    if dup.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Transaction already recorded")

    platform_fee, pool_amount = solana_service.compute_entry_split(data.amount_lamports)
    entry = CryptoEntry(
        user_id=data.user_id,
        stage_id=data.stage_id,
        tx_signature=data.tx_signature,
        amount_lamports=str(data.amount_lamports),
        platform_fee_lamports=str(platform_fee),
        pool_lamports=str(pool_amount),
    )
    session.add(entry)

    from decimal import Decimal
    stage.total_collected = Decimal(str(stage.total_collected or 0)) + Decimal(pool_amount + platform_fee)
    stage.prize_pool = Decimal(str(stage.prize_pool or 0)) + Decimal(pool_amount)

    participant = await session.execute(
        select(StageParticipant).where(
            StageParticipant.user_id == data.user_id,
            StageParticipant.stage_id == data.stage_id,
        )
    )
    p = participant.scalar_one_or_none()
    if not p:
        p = StageParticipant(user_id=data.user_id, stage_id=data.stage_id)
        session.add(p)
    p.paid = True
    await session.commit()
    return {
        "status": "confirmed",
        "platform_fee_lamports": platform_fee,
        "pool_lamports": pool_amount,
        "platform_fee_sol": lamports_to_sol(platform_fee),
        "pool_sol": lamports_to_sol(pool_amount),
    }


@router.post("/stages/{stage_id}/finalize")
async def finalize_global_stage(
    stage_id: str,
    request: Request,
    session: AsyncSession = Depends(get_session),
    admin: dict = Depends(verify_admin_jwt),
):
    settings = get_settings()
    await check_rate_limit(request, "finalize", 5, 60)

    stage = await session.get(Stage, stage_id)
    if not stage or stage.region != "GLOBAL":
        raise HTTPException(status_code=404, detail="Global stage not found")
    if stage.status == "finished":
        raise HTTPException(status_code=400, detail="Already finalized")

    payouts = await distribute_prizes(session, stage_id)
    if len(payouts) < 1:
        raise HTTPException(status_code=400, detail="No winners to pay")

    try:
        payload = solana_service.build_finalize_payload(stage, payouts)
        tx_stub = solana_service.build_finalize_transaction_stub(payload)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    stage.status = "finished"
    stage.on_chain_status = "pending_finalize"
    await log_action(
        session,
        actor_id=admin["sub"],
        action="global_stage_finalize",
        resource_type="stage",
        resource_id=stage_id,
        region="GLOBAL",
        details={"transparency_hash": tx_stub["transparency_hash"], "winners": len(payouts)},
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()

    return {
        "status": "ready_for_onchain",
        "payouts": payouts,
        "solana_transaction": tx_stub,
        "message": "Sign finalize_stage with oracle wallet on Solana devnet/mainnet",
    }
