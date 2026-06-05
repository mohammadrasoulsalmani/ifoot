"""Region split and Solana integration tests."""

from app.models.region import GLOBAL_TOP10_SPLITS, IR_TOP3_SPLITS, REGION_CONFIG, Region
from app.services.prize import calculate_prize_pool, calculate_platform_fee, get_prize_splits
from app.services.solana.service import solana_service
from decimal import Decimal


def test_global_splits_sum_to_100():
    assert sum(GLOBAL_TOP10_SPLITS.values()) == 100.0


def test_ir_splits_sum_to_100():
    assert sum(IR_TOP3_SPLITS.values()) == 100.0


def test_global_platform_fee_12_percent():
    cfg = REGION_CONFIG[Region.GLOBAL]
    assert cfg["platform_fee_percent"] == 12
    assert cfg["prize_percent"] == 88


def test_global_prize_pool_calculation():
    total = Decimal("1000")
    pool = calculate_prize_pool(total, "GLOBAL")
    assert pool == Decimal("880.00")


def test_global_platform_fee_calculation():
    total = Decimal("1000")
    fee = calculate_platform_fee(total, "GLOBAL")
    assert fee == Decimal("120.00")


def test_entry_split_lamports():
    platform, pool = solana_service.compute_entry_split(1_000_000_000)
    assert platform == 120_000_000
    assert pool == 880_000_000


def test_global_top10_splits_count():
    splits = get_prize_splits("GLOBAL")
    assert len(splits) == 10
