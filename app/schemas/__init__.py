from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, Field


class UserRegister(BaseModel):
    telegram_id: int | None = None
    bale_id: str | None = None
    username: str | None = None
    full_name: str | None = None
    referral_code: str | None = None


class UserOut(BaseModel):
    id: str
    telegram_id: int | None
    bale_id: str | None
    username: str | None
    full_name: str | None
    referral_code: str
    referred_by: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class TournamentCreate(BaseModel):
    name: str
    slug: str
    league: str | None = None
    description: str | None = None


class TournamentOut(BaseModel):
    id: str
    name: str
    slug: str
    league: str | None
    description: str | None
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class StageCreate(BaseModel):
    name: str
    entry_fee: Decimal = Field(gt=0)
    tournament_id: str | None = None
    is_private: bool = False
    invite_code: str | None = None
    region: str = "IR"
    name_en: str | None = None
    entry_fee_lamports: int | None = None
    ends_at: datetime | None = None


class StageUpdate(BaseModel):
    name: str | None = None
    status: str | None = None
    entry_fee: Decimal | None = None


class StageOut(BaseModel):
    id: str
    name: str
    tournament_id: str | None
    entry_fee: Decimal
    prize_pool: Decimal
    total_collected: Decimal
    status: str
    is_private: bool
    invite_code: str | None
    region: str
    name_en: str | None = None
    on_chain_status: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class MatchCreate(BaseModel):
    stage_id: str
    team_a: str
    team_b: str
    match_time: datetime


class MatchOut(BaseModel):
    id: str
    stage_id: str
    team_a: str
    team_b: str
    match_time: datetime
    result_team_a: int | None
    result_team_b: int | None
    status: str

    model_config = {"from_attributes": True}


class MatchResultUpdate(BaseModel):
    result_team_a: int = Field(ge=0)
    result_team_b: int = Field(ge=0)


class PredictionCreate(BaseModel):
    user_id: str
    match_id: str
    predicted_team_a: int = Field(ge=0)
    predicted_team_b: int = Field(ge=0)


class PredictionOut(BaseModel):
    id: str
    user_id: str
    match_id: str
    predicted_team_a: int
    predicted_team_b: int
    points: int
    status: str

    model_config = {"from_attributes": True}


class PaymentCreate(BaseModel):
    user_id: str
    stage_id: str
    method: str = "card_transfer"
    invite_code: str | None = None


class PaymentInitiate(BaseModel):
    user_id: str
    stage_id: str
    gateway: str = "zarinpal"
    invite_code: str | None = None


class PaymentReceiptSubmit(BaseModel):
    receipt_note: str


class PaymentOut(BaseModel):
    id: str
    user_id: str
    stage_id: str
    amount: Decimal
    method: str
    status: str
    gateway: str | None = None
    transaction_id: str | None = None
    gateway_url: str | None = None
    receipt_note: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class GatewayInitOut(BaseModel):
    payment_id: str
    transaction_id: str
    amount: float
    gateway_url: str
    gateway: str


class LeaderboardEntry(BaseModel):
    rank: int
    user_id: str
    username: str
    total_points: int


class PrizePayout(BaseModel):
    rank: int
    user_id: str
    username: str
    total_points: int
    prize_amount: float


class UserDashboard(BaseModel):
    user_id: str
    username: str | None
    referral_code: str
    total_predictions: int
    total_points: int
    total_earnings: float
    referral_commission: float
    referrals_count: int
    stage_ranks: list[dict]


class AdminStats(BaseModel):
    total_users: int
    total_stages: int
    total_matches: int
    pending_payments: int
    total_collected: float
    active_tournaments: int
