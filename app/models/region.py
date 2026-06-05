import enum


class Region(str, enum.Enum):
    IR = "IR"
    GLOBAL = "GLOBAL"


class Locale(str, enum.Enum):
    FA = "fa"
    EN = "en"


# Platform fee per region
REGION_CONFIG = {
    Region.IR: {
        "platform_fee_percent": 10,
        "prize_percent": 90,
        "referral_from_platform": 3,
        "top_winners": 3,
        "currency": "IRR",
        "payment": "fiat_bot",
    },
    Region.GLOBAL: {
        "platform_fee_percent": 12,
        "prize_percent": 88,
        "referral_from_platform": 0,
        "top_winners": 10,
        "currency": "SOL",
        "payment": "solana_contract",
    },
}

# Transparent top-10 split for GLOBAL (must sum to 100)
GLOBAL_TOP10_SPLITS = {
    1: 20.0,
    2: 15.0,
    3: 12.0,
    4: 10.0,
    5: 8.0,
    6: 8.0,
    7: 7.0,
    8: 7.0,
    9: 6.0,
    10: 7.0,
}

IR_TOP3_SPLITS = {1: 50.0, 2: 30.0, 3: 20.0}
