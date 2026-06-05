"""Bale bot — uses Bale's Telegram-compatible API."""

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.client.telegram import TelegramAPIServer
from aiogram.filters import Command, CommandStart
from aiogram.types import Message

from app.core.config import get_settings
from app.core.database import async_session_factory, init_db
from app.bots.common import handlers as h

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
settings = get_settings()


def create_bale_bot() -> Bot:
    session = AiohttpSession(api=TelegramAPIServer.from_base(settings.BALE_BOT_URL))
    return Bot(token=settings.BALE_BOT_TOKEN, session=session)


def create_dispatcher() -> Dispatcher:
    dp = Dispatcher()

    @dp.message(CommandStart())
    async def cmd_start(message: Message):
        args = message.text.split(maxsplit=1)
        ref_code = args[1] if len(args) > 1 else None
        async with async_session_factory() as session:
            text = await h.handle_start(
                session,
                bale_id=str(message.from_user.id),
                username=message.from_user.username,
                full_name=message.from_user.full_name,
                referral_code=ref_code,
            )
        await message.answer(text, parse_mode="Markdown")

    @dp.message(Command("help"))
    async def cmd_help(message: Message):
        await message.answer(h.HELP_TEXT, parse_mode="Markdown")

    @dp.message(Command("stages"))
    async def cmd_stages(message: Message):
        async with async_session_factory() as session:
            text = await h.handle_stages(session)
        await message.answer(text, parse_mode="Markdown")

    @dp.message(Command("join"))
    async def cmd_join(message: Message):
        parts = message.text.split(maxsplit=2)
        if len(parts) < 2:
            await message.answer("Usage: /join <stage_id> [invite_code]")
            return
        invite = parts[2].strip() if len(parts) > 2 else None
        async with async_session_factory() as session:
            user = await h.resolve_user(session, bale_id=str(message.from_user.id))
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
            user = await h.resolve_user(session, bale_id=str(message.from_user.id))
            if not user:
                await message.answer("Please /start first.")
                return
            text = await h.handle_gateway_pay(session, user.id, parts[1].strip(), invite)
        await message.answer(text, parse_mode="Markdown")

    @dp.message(Command("predict"))
    async def cmd_predict(message: Message):
        parts = message.text.split(maxsplit=2)
        async with async_session_factory() as session:
            user = await h.resolve_user(session, bale_id=str(message.from_user.id))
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
            user = await h.resolve_user(session, bale_id=str(message.from_user.id))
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
            user = await h.resolve_user(session, bale_id=str(message.from_user.id))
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
            user = await h.resolve_user(session, bale_id=str(message.from_user.id))
            if not user:
                await message.answer("لطفاً اول /start بزنید.")
                return
            text = await h.handle_live_links(session, user.id, stage_prefix)
        await message.answer(text, parse_mode="Markdown", disable_web_page_preview=False)

    @dp.message(Command("profile", "پروفایل"))
    async def cmd_profile(message: Message):
        async with async_session_factory() as session:
            user = await h.resolve_user(session, bale_id=str(message.from_user.id))
            if not user:
                await message.answer("لطفاً اول /start بزنید.")
                return
            text = await h.handle_profile_link(user.id)
        await message.answer(text, parse_mode="Markdown", disable_web_page_preview=False)

    @dp.message(Command("me", "من"))
    async def cmd_me(message: Message):
        async with async_session_factory() as session:
            user = await h.resolve_user(session, bale_id=str(message.from_user.id))
            if not user:
                await message.answer("لطفاً اول /start بزنید.")
                return
            text = await h.handle_me_link(user.id)
        await message.answer(text, parse_mode="Markdown", disable_web_page_preview=False)

    @dp.message(Command("links", "لینک"))
    async def cmd_links(message: Message):
        async with async_session_factory() as session:
            user = await h.resolve_user(session, bale_id=str(message.from_user.id))
            if not user:
                await message.answer("لطفاً اول /start بزنید.")
                return
            text = await h.handle_all_links(session, user.id)
        await message.answer(text, parse_mode="Markdown", disable_web_page_preview=False)

    return dp


async def main():
    if not settings.BALE_BOT_TOKEN:
        raise SystemExit("BALE_BOT_TOKEN is not set in .env")

    await init_db()
    bot = create_bale_bot()
    dp = create_dispatcher()
    logger.info("Bale bot starting...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
