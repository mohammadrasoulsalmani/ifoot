"""Shared bot command handlers used by Telegram and Bale."""

from datetime import datetime
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.stage import Stage
from app.models.match import Match
from app.models.prediction import Prediction
from app.models.participant import StageParticipant
from app.models.user import User
from app.services.user import register_user, get_user_by_telegram, get_user_by_bale
from app.services.payment import create_payment
from app.services.gateway import initiate_gateway_payment
from app.services.match import submit_prediction
from app.services.leaderboard import get_leaderboard


from app.services.i18n.messages import t, locale_for_region
from app.bots.keyboards import region_keyboard, main_menu_keyboard, stages_keyboard
from app.services.user_pages import (
    generate_live_link,
    generate_profile_link,
    generate_me_link,
)
from app.models.crypto_wallet import CryptoWallet
from app.services.solana.service import solana_service
from app.models.region import REGION_CONFIG, Region


HELP_TEXT = """
🏆 *ربات پیش‌بینی فوتبال — فوتینو*

*مدیریت اصلی از ربات:*
/start — ثبت‌نام
/stages — لیست مراحل
/join — ثبت‌نام در مرحله (پرداخت از ربات)
/predict — ثبت پیش‌بینی
/mypredictions — پیش‌بینی‌های من

*صفحات مشاهده (لینک امن):*
/live — 🏅 لیدربورد لایو + جایزه لحظه‌ای
/me — 📊 وضعیت و رتبه من
/profile — 👤 تکمیل پروفایل
/links — 🔗 همه لینک‌ها

/referral — لینک دعوت
/help — راهنما

*امتیازدهی:*
✅ نتیجه دقیق → ۱۲۰
✅ اختلاف گل → ۸۰
✅ برنده درست → ۶۰
❌ اشتباه → -۲۰
"""


async def handle_start(
    session: AsyncSession,
    *,
    telegram_id: int | None = None,
    bale_id: str | None = None,
    username: str | None = None,
    full_name: str | None = None,
    referral_code: str | None = None,
) -> str:
    user = await register_user(
        session,
        telegram_id=telegram_id,
        bale_id=bale_id,
        username=username,
        full_name=full_name,
        referral_code=referral_code,
    )
    await session.commit()
    name = user.full_name or user.username or "Player"
    return (
        f"سلام {name}! 🎉\n\n"
        f"کد معرف شما: `{user.referral_code}`\n\n"
        f"📌 *همه کارها از ربات:*\n"
        f"/stages — مراحل\n"
        f"/predict — پیش‌بینی\n"
        f"/live — جایزه لایو + ۵۰ نفر اول\n"
        f"/profile — تکمیل پروفایل\n"
        f"/help — راهنما"
    )


async def handle_stages(session: AsyncSession, user_region: str = "IR") -> str:
    result = await session.execute(
        select(Stage)
        .where(
            Stage.region == user_region,
            Stage.status.in_(["open", "running"]),
        )
        .order_by(Stage.created_at)
    )
    stages = result.scalars().all()
    if not stages:
        return "No open stages right now. Check back soon!"

    lines = ["📋 *Open Stages*\n"]
    for s in stages:
        private = " 🔒" if s.is_private else ""
        lines.append(
            f"• *{s.name}*{private}\n"
            f"  ID: `{s.id[:8]}`\n"
            f"  Fee: {s.entry_fee} | Pool: {s.prize_pool}\n"
            f"  Status: {s.status}\n"
        )
    lines.append("\nUse /join <stage_id> [invite_code] to enroll.")
    return "\n".join(lines)


async def handle_join(
    session: AsyncSession, user_id: str, stage_prefix: str, invite_code: str | None = None
) -> str:
    result = await session.execute(select(Stage))
    stage = None
    for s in result.scalars():
        if s.id.startswith(stage_prefix) or s.name.lower() == stage_prefix.lower():
            stage = s
            break
    if not stage:
        return "Stage not found. Use /stages to see available stages."

    try:
        payment = await create_payment(session, user_id, stage.id, invite_code=invite_code)
        await session.commit()
        return (
            f"💳 Payment request created for *{stage.name}*\n\n"
            f"Amount: {payment.amount}\n"
            f"Payment ID: `{payment.id[:8]}`\n\n"
            f"Options:\n"
            f"• Transfer manually, then contact admin\n"
            f"• Use /pay {payment.id[:8]} for online gateway\n\n"
            f"Once confirmed, use /predict to submit predictions."
        )
    except ValueError as e:
        return f"❌ {e}"


async def handle_gateway_pay(
    session: AsyncSession, user_id: str, stage_prefix: str, invite_code: str | None = None
) -> str:
    result = await session.execute(select(Stage))
    stage = None
    for s in result.scalars():
        if s.id.startswith(stage_prefix) or s.name.lower() == stage_prefix.lower():
            stage = s
            break
    if not stage:
        return "Stage not found."

    try:
        payment = await create_payment(session, user_id, stage.id, "gateway", invite_code)
        gateway = await initiate_gateway_payment(session, payment)
        await session.commit()
        return (
            f"💳 Online payment for *{stage.name}*\n\n"
            f"Amount: {gateway['amount']}\n"
            f"Pay here: {gateway['gateway_url']}\n\n"
            f"Payment completes automatically after confirmation."
        )
    except ValueError as e:
        return f"❌ {e}"


async def handle_predict_list(session: AsyncSession, user_id: str) -> str:
    user = await session.get(User, user_id)
    if user and not user.profile_completed:
        profile_link = generate_profile_link(user_id)
        return (
            f"⚠️ *پروفایل ناقص است*\n\n"
            f"قبل از پیش‌بینی، پروفایل را تکمیل کنید:\n"
            f"🔗 {profile_link}\n\n"
            f"یا از ربات: /profile"
        )

    enrolled = await session.execute(
        select(StageParticipant).where(
            StageParticipant.user_id == user_id,
            StageParticipant.paid.is_(True),
        )
    )
    stage_ids = [p.stage_id for p in enrolled.scalars()]
    if not stage_ids:
        return "You need to join and pay for a stage first. Use /join."

    now = datetime.utcnow()
    matches = await session.execute(
        select(Match).where(
            Match.stage_id.in_(stage_ids),
            Match.status == "upcoming",
            Match.match_time > now,
        ).order_by(Match.match_time)
    )
    match_list = matches.scalars().all()
    if not match_list:
        return "No upcoming matches available for prediction."

    lines = ["⚽ *Upcoming Matches*\n"]
    for m in match_list:
        lines.append(
            f"• `{m.id[:8]}` {m.team_a} vs {m.team_b}\n"
            f"  🕐 {m.match_time.strftime('%Y-%m-%d %H:%M')}\n"
        )
    lines.append("\nSend: /predict <match_id> <score_a>-<score_b>")
    lines.append("Example: /predict abc12345 2-1")
    return "\n".join(lines)


async def handle_predict_submit(
    session: AsyncSession, user_id: str, match_prefix: str, score: str
) -> str:
    result = await session.execute(select(Match))
    match = None
    for m in result.scalars():
        if m.id.startswith(match_prefix):
            match = m
            break
    if not match:
        return "Match not found."

    try:
        parts = score.replace(":", "-").split("-")
        pred_a, pred_b = int(parts[0]), int(parts[1])
    except (ValueError, IndexError):
        return "Invalid score format. Use: /predict <id> 2-1"

    try:
        pred = await submit_prediction(session, user_id, match.id, pred_a, pred_b)
        await session.commit()
        return (
            f"✅ Prediction saved!\n\n"
            f"{match.team_a} {pred.predicted_team_a} - "
            f"{pred.predicted_team_b} {match.team_b}"
        )
    except ValueError as e:
        return f"❌ {e}"


async def handle_my_predictions(session: AsyncSession, user_id: str) -> str:
    result = await session.execute(
        select(Prediction, Match)
        .join(Match, Prediction.match_id == Match.id)
        .where(Prediction.user_id == user_id)
        .order_by(Match.match_time)
    )
    rows = result.all()
    if not rows:
        return "No predictions yet. Use /predict to submit."

    lines = ["📝 *Your Predictions*\n"]
    for pred, match in rows:
        pts = f" ({pred.points} pts)" if pred.status == "scored" else ""
        lines.append(
            f"• {match.team_a} {pred.predicted_team_a}-{pred.predicted_team_b} "
            f"{match.team_b}{pts}\n"
            f"  Status: {pred.status}\n"
        )
    return "\n".join(lines)


async def handle_leaderboard(session: AsyncSession, stage_prefix: str | None = None) -> str:
    if stage_prefix:
        result = await session.execute(select(Stage))
        stage = None
        for s in result.scalars():
            if s.id.startswith(stage_prefix) or s.name.lower() == stage_prefix.lower():
                stage = s
                break
        if not stage:
            return "Stage not found."
        stages = [stage]
    else:
        result = await session.execute(
            select(Stage).where(Stage.status.in_(["running", "finished", "open"]))
        )
        stages = result.scalars().all()
        if not stages:
            return "No stages available."

    lines = ["🏅 *Leaderboard*\n"]
    for stage in stages[:3]:
        board = await get_leaderboard(session, stage.id, limit=10)
        lines.append(f"*{stage.name}*")
        if not board:
            lines.append("  No participants yet.\n")
            continue
        for entry in board:
            medal = {1: "🥇", 2: "🥈", 3: "🥉"}.get(entry["rank"], "  ")
            lines.append(f"  {medal}{entry['rank']}. {entry['username']} — {entry['total_points']} pts")
        lines.append("")
    return "\n".join(lines)


async def handle_live_links(
    session: AsyncSession, user_id: str, stage_prefix: str | None = None
) -> str:
    if stage_prefix:
        result = await session.execute(select(Stage))
        stage = None
        for s in result.scalars():
            if s.id.startswith(stage_prefix) or s.name.lower() == stage_prefix.lower():
                stage = s
                break
        if not stage:
            return "مرحله پیدا نشد."
        link = generate_live_link(user_id, stage.id)
        return (
            f"🏅 *{stage.name}* — لیدربورد لایو\n\n"
            f"💰 جایزه لحظه‌ای: {stage.prize_pool} ریال\n\n"
            f"🔗 [مشاهده ۵۰ نفر اول]({link})\n\n"
            f"⏱ لینک ۲ ساعت اعتبار دارد."
        )

    result = await session.execute(
        select(Stage).where(Stage.status.in_(["open", "running", "closed"])).order_by(Stage.created_at)
    )
    stages = result.scalars().all()
    if not stages:
        return "مرحله فعالی وجود ندارد."

    lines = ["🏅 *لینک لیدربورد لایو + جایزه*\n"]
    for s in stages[:5]:
        link = generate_live_link(user_id, s.id)
        lines.append(f"• *{s.name}* — جایزه: {s.prize_pool}\n  🔗 {link}\n")
    lines.append("\n/live <stage_id> برای یک مرحله خاص")
    return "\n".join(lines)


async def handle_profile_link(user_id: str) -> str:
    link = generate_profile_link(user_id)
    return (
        f"👤 *تکمیل پروفایل*\n\n"
        f"🔗 [باز کردن صفحه پروفایل]({link})\n\n"
        f"پرداخت فقط از طریق ربات انجام می‌شود.\n"
        f"⏱ لینک ۲ ساعت اعتبار دارد."
    )


async def handle_me_link(user_id: str) -> str:
    link = generate_me_link(user_id)
    return (
        f"📊 *وضعیت من*\n\n"
        f"🔗 [مشاهده رتبه و امتیاز]({link})\n\n"
        f"⏱ لینک ۲ ساعت اعتبار دارد."
    )


async def handle_all_links(session: AsyncSession, user_id: str) -> str:
    profile = generate_profile_link(user_id)
    me = generate_me_link(user_id)
    lines = [
        "🔗 *لینک‌های شما*\n",
        f"👤 پروفایل:\n{profile}\n",
        f"📊 وضعیت من:\n{me}\n",
    ]
    result = await session.execute(
        select(Stage).where(Stage.status.in_(["open", "running"])).limit(3)
    )
    for s in result.scalars():
        lines.append(f"🏅 {s.name}:\n{generate_live_link(user_id, s.id)}\n")
    lines.append("\n⚠️ لینک‌ها شخصی و امن هستند. به اشتراک نگذارید.")
    return "\n".join(lines)


async def handle_referral(session: AsyncSession, user_id: str, bot_username: str) -> str:
    user = await session.get(User, user_id)
    if not user:
        return "User not found."
    link = f"https://t.me/{bot_username}?start={user.referral_code}"
    return (
        f"🔗 *Your Referral Link*\n\n"
        f"Code: `{user.referral_code}`\n"
        f"Link: {link}\n\n"
        f"You earn 3% of platform fees from referred users."
    )


async def handle_set_region(session: AsyncSession, user_id: str, region: str) -> str:
    if region not in ("IR", "GLOBAL"):
        return "Invalid region."
    user = await session.get(User, user_id)
    if not user:
        return "User not found."
    user.region = region
    user.locale = locale_for_region(region)
    await session.commit()
    if region == "GLOBAL":
        return t("en", "region_set_global") + "\n\n" + t("en", "wallet_prompt")
    return t("fa", "region_set_ir")


async def handle_wallet(session: AsyncSession, user_id: str, pubkey: str) -> str:
    user = await session.get(User, user_id)
    if not user:
        return "User not found."
    locale = user.locale or "en"
    if not solana_service.validate_pubkey(pubkey):
        return t(locale, "wallet_invalid")
    existing = await session.execute(
        select(CryptoWallet).where(CryptoWallet.user_id == user_id, CryptoWallet.chain == "solana")
    )
    wallet = existing.scalar_one_or_none()
    if wallet:
        wallet.pubkey = pubkey
        wallet.verified = True
        wallet.verified_at = datetime.utcnow()
    else:
        session.add(
            CryptoWallet(
                user_id=user_id,
                pubkey=pubkey,
                verified=True,
                verified_at=datetime.utcnow(),
            )
        )
    user.region = "GLOBAL"
    user.locale = "en"
    await session.commit()
    cfg = REGION_CONFIG[Region.GLOBAL]
    return (
        t(locale, "wallet_saved", pubkey=pubkey)
        + f"\n\n💎 *Solana Contract*\n"
        f"Platform: {cfg['platform_fee_percent']}% · Pool: {cfg['prize_percent']}%\n"
        f"Top {cfg['top_winners']} auto payout on-chain"
    )


async def handle_help(user: User) -> str:
    region = user.region or "IR"
    locale = user.locale or locale_for_region(region)
    if region == "GLOBAL":
        return t(locale, "help_global")
    return t(locale, "help_ir")


async def resolve_user(
    session: AsyncSession,
    telegram_id: int | None = None,
    bale_id: str | None = None,
):
    if telegram_id:
        return await get_user_by_telegram(session, telegram_id)
    if bale_id:
        return await get_user_by_bale(session, bale_id)
    return None
