"""Inline keyboards for Telegram/Bale bots."""

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def region_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🇮🇷 Iran (IR)", callback_data="region:IR"),
                InlineKeyboardButton(text="🌍 Global (Solana)", callback_data="region:GLOBAL"),
            ]
        ]
    )


def stages_keyboard(stages: list, locale: str = "fa") -> InlineKeyboardMarkup:
    rows = []
    for s in stages[:8]:
        label = s.name if locale == "fa" else (s.name_en or s.name)
        prefix = "🔒 " if s.is_private else ""
        rows.append(
            [InlineKeyboardButton(text=f"{prefix}{label}", callback_data=f"stage:{s.id[:8]}")]
        )
    rows.append([InlineKeyboardButton(text="🔄 Refresh", callback_data="refresh:stages")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def live_links_keyboard(stages: list, locale: str = "fa") -> InlineKeyboardMarkup:
    rows = []
    for s in stages[:5]:
        label = s.name if locale == "fa" else (s.name_en or s.name)
        rows.append(
            [InlineKeyboardButton(text=f"🏅 {label}", callback_data=f"live:{s.id}")]
        )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def main_menu_keyboard(region: str, locale: str) -> InlineKeyboardMarkup:
    if region == "GLOBAL":
        return InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(text="📋 Stages", callback_data="menu:stages"),
                    InlineKeyboardButton(text="👛 Wallet", callback_data="menu:wallet"),
                ],
                [
                    InlineKeyboardButton(text="🏅 Live Pool", callback_data="menu:live"),
                    InlineKeyboardButton(text="📊 My Stats", callback_data="menu:me"),
                ],
                [
                    InlineKeyboardButton(text="👤 Profile", callback_data="menu:profile"),
                    InlineKeyboardButton(text="🌍 Region", callback_data="menu:region"),
                ],
            ]
        )
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="📋 مراحل", callback_data="menu:stages"),
                InlineKeyboardButton(text="🏅 لایو", callback_data="menu:live"),
            ],
            [
                InlineKeyboardButton(text="📊 وضعیت من", callback_data="menu:me"),
                InlineKeyboardButton(text="👤 پروفایل", callback_data="menu:profile"),
            ],
            [
                InlineKeyboardButton(text="🌍 منطقه", callback_data="menu:region"),
            ],
        ]
    )
