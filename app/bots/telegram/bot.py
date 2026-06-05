import asyncio
import logging

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import Message, CallbackQuery
from sqlalchemy import select

from app.core.config import get_settings
from app.core.database import async_session_factory, init_db
from app.models.stage import Stage
from app.bots.common import handlers as h
from app.bots.keyboards import stages_keyboard, region_keyboard, main_menu_keyboard
from app.services.i18n.messages import t

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
settings = get_settings()


def create_dispatcher() -> Dispatcher:
    dp = Dispatcher()

    @dp.message(CommandStart())
    async def cmd_start(message: Message):
        args = message.text.split(maxsplit=1)
        ref_code = args[1] if len(args) > 1 else None
        async with async_session_factory() as session:
            text = await h.handle_start(
                session,
                telegram_id=message.from_user.id,
                username=message.from_user.username,
                full_name=message.from_user.full_name,
                referral_code=ref_code,
            )
            user = await h.resolve_user(session, telegram_id=message.from_user.id)
        kb = main_menu_keyboard(user.region if user else "IR", user.locale if user else "fa") if user else None
        await message.answer(text, parse_mode="Markdown", reply_markup=kb)

    @dp.message(Command("help"))
    async def cmd_help(message: Message):
        async with async_session_factory() as session:
            user = await h.resolve_user(session, telegram_id=message.from_user.id)
            text = h.handle_help(user) if user else h.HELP_TEXT
        await message.answer(text, parse_mode="Markdown")

    @dp.message(Command("region"))
    async def cmd_region(message: Message):
        async with async_session_factory() as session:
            user = await h.resolve_user(session, telegram_id=message.from_user.id)
            if not user:
                await message.answer("لطفاً /start بزنید.")
                return
            locale = user.locale or "fa"
            await message.answer(
                t(locale, "choose_region"),
                reply_markup=region_keyboard(),
            )

    @dp.message(Command("wallet"))
    async def cmd_wallet(message: Message):
        parts = message.text.split(maxsplit=1)
        async with async_session_factory() as session:
            user = await h.resolve_user(session, telegram_id=message.from_user.id)
            if not user:
                await message.answer("Please /start first.")
                return
            if len(parts) < 2:
                await message.answer(t(user.locale or "en", "wallet_prompt"))
                return
            text = await h.handle_wallet(session, user.id, parts[1].strip())
        await message.answer(text, parse_mode="Markdown")

    @dp.callback_query(F.data.startswith("region:"))
    async def cb_region(callback):
        region = callback.data.split(":")[1]
        async with async_session_factory() as session:
            user = await h.resolve_user(session, telegram_id=callback.from_user.id)
            if not user:
                await callback.answer("Start bot first")
                return
            text = await h.handle_set_region(session, user.id, region)
        await callback.message.edit_text(text, parse_mode="Markdown")
        await callback.answer()

    @dp.callback_query(F.data.startswith("menu:"))
    async def cb_menu(callback: CallbackQuery):
        action = callback.data.split(":")[1]
        async with async_session_factory() as session:
            user = await h.resolve_user(session, telegram_id=callback.from_user.id)
            if not user:
                await callback.answer("Start first")
                return
            region = user.region or "IR"
            locale = user.locale or "fa"
            if action == "stages":
                text = await h.handle_stages(session, region)
                stages = (await session.execute(
                    select(Stage).where(Stage.region == region, Stage.status.in_(["open", "running"]))
                )).scalars().all()
                await callback.message.edit_text(
                    text, parse_mode="Markdown", reply_markup=stages_keyboard(stages, locale)
                )
            elif action == "live":
                text = await h.handle_live_links(session, user.id)
                await callback.message.edit_text(text, parse_mode="Markdown")
            elif action == "profile":
                text = await h.handle_profile_link(user.id)
                await callback.message.edit_text(text, parse_mode="Markdown")
            elif action == "me":
                text = await h.handle_me_link(user.id)
                await callback.message.edit_text(text, parse_mode="Markdown")
            elif action == "wallet":
                await callback.message.edit_text(t(locale, "wallet_prompt"))
            elif action == "region":
                await callback.message.edit_text(
                    t(locale, "choose_region"), reply_markup=region_keyboard()
                )
        await callback.answer()

    @dp.message(Command("stages"))
    async def cmd_stages(message: Message):
        async with async_session_factory() as session:
            user = await h.resolve_user(session, telegram_id=message.from_user.id)
            region = user.region if user else "IR"
            text = await h.handle_stages(session, region)
            if user:
                from sqlalchemy import select
                from app.models.stage import Stage
                stages = (await session.execute(
                    select(Stage).where(Stage.region == region, Stage.status.in_(["open", "running"]))
                )).scalars().all()
                await message.answer(
                    text, parse_mode="Markdown",
                    reply_markup=stages_keyboard(stages, user.locale or "fa"),
                )
            else:
                await message.answer(text, parse_mode="Markdown")

    @dp.message(Command("join"))
    async def cmd_join(message: Message):
        parts = message.text.split(maxsplit=2)
        if len(parts) < 2:
            await message.answer("Usage: /join <stage_id> [invite_code]")
            return
        invite = parts[2].strip() if len(parts) > 2 else None
        async with async_session_factory() as session:
            user = await h.resolve_user(session, telegram_id=message.from_user.id)
            if not user:
                await message.answer("Please /start first.")
                return
            text = await h.handle_join(session, user.id, parts[1].strip(), invite)
        await message.answer(text, parse_mode="Markdown")

    @dp.message(Command("pay"))
    async def cmd_pay(message: Message):
        parts = message.text.split(maxsplit=2)
        if len(parts) < 2:
            await message.answer("Usage: /pay <stage_id> [invite_code]")
            return
        invite = parts[2].strip() if len(parts) > 2 else None
        async with async_session_factory() as session:
            user = await h.resolve_user(session, telegram_id=message.from_user.id)
            if not user:
                await message.answer("Please /start first.")
                return
            text = await h.handle_gateway_pay(session, user.id, parts[1].strip(), invite)
        await message.answer(text, parse_mode="Markdown")

    @dp.message(Command("predict"))
    async def cmd_predict(message: Message):
        parts = message.text.split(maxsplit=2)
        async with async_session_factory() as session:
            user = await h.resolve_user(session, telegram_id=message.from_user.id)
            if not user:
                await message.answer("Please /start first.")
                return
            if len(parts) == 1:
                text = await h.handle_predict_list(session, user.id)
            elif len(parts) == 3:
                text = await h.handle_predict_submit(session, user.id, parts[1], parts[2])
            else:
                text = "Usage: /predict  OR  /predict <match_id> <2-1>"
        await message.answer(text, parse_mode="Markdown")

    @dp.message(Command("mypredictions"))
    async def cmd_my_predictions(message: Message):
        async with async_session_factory() as session:
            user = await h.resolve_user(session, telegram_id=message.from_user.id)
            if not user:
                await message.answer("Please /start first.")
                return
            text = await h.handle_my_predictions(session, user.id)
        await message.answer(text, parse_mode="Markdown")

    @dp.message(Command("leaderboard"))
    async def cmd_leaderboard(message: Message):
        parts = message.text.split(maxsplit=1)
        stage_prefix = parts[1].strip() if len(parts) > 1 else None
        async with async_session_factory() as session:
            text = await h.handle_leaderboard(session, stage_prefix)
        await message.answer(text, parse_mode="Markdown")

    @dp.message(Command("referral"))
    async def cmd_referral(message: Message):
        bot_info = await message.bot.get_me()
        async with async_session_factory() as session:
            user = await h.resolve_user(session, telegram_id=message.from_user.id)
            if not user:
                await message.answer("لطفاً اول /start بزنید.")
                return
            text = await h.handle_referral(session, user.id, bot_info.username)
        await message.answer(text, parse_mode="Markdown")

    @dp.message(Command("live", "لایو", "prize", "جایزه"))
    async def cmd_live(message: Message):
        parts = message.text.split(maxsplit=1)
        stage_prefix = parts[1].strip() if len(parts) > 1 else None
        async with async_session_factory() as session:
            user = await h.resolve_user(session, telegram_id=message.from_user.id)
            if not user:
                await message.answer("لطفاً اول /start بزنید.")
                return
            text = await h.handle_live_links(session, user.id, stage_prefix)
        await message.answer(text, parse_mode="Markdown", disable_web_page_preview=False)

    @dp.message(Command("profile", "پروفایل"))
    async def cmd_profile(message: Message):
        async with async_session_factory() as session:
            user = await h.resolve_user(session, telegram_id=message.from_user.id)
            if not user:
                await message.answer("لطفاً اول /start بزنید.")
                return
            text = await h.handle_profile_link(user.id)
        await message.answer(text, parse_mode="Markdown", disable_web_page_preview=False)

    @dp.message(Command("me", "من"))
    async def cmd_me(message: Message):
        async with async_session_factory() as session:
            user = await h.resolve_user(session, telegram_id=message.from_user.id)
            if not user:
                await message.answer("لطفاً اول /start بزنید.")
                return
            text = await h.handle_me_link(user.id)
        await message.answer(text, parse_mode="Markdown", disable_web_page_preview=False)

    @dp.message(Command("links", "لینک"))
    async def cmd_links(message: Message):
        async with async_session_factory() as session:
            user = await h.resolve_user(session, telegram_id=message.from_user.id)
            if not user:
                await message.answer("لطفاً اول /start بزنید.")
                return
            text = await h.handle_all_links(session, user.id)
        await message.answer(text, parse_mode="Markdown", disable_web_page_preview=False)

    return dp


async def main():
    if not settings.TELEGRAM_BOT_TOKEN:
        raise SystemExit("TELEGRAM_BOT_TOKEN is not set in .env")

    await init_db()
    bot = Bot(token=settings.TELEGRAM_BOT_TOKEN)
    dp = create_dispatcher()
    logger.info("Telegram bot starting...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
