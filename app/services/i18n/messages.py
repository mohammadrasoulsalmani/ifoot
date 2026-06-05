"""Bilingual messages for IR (fa) and GLOBAL (en) bots."""

MESSAGES = {
    "fa": {
        "welcome": "سلام {name}! 🎉\n\n🌍 منطقه: *ایران (IR)*\nکد معرف: `{referral}`\n\n/stages — مراحل\n/live — جایزه لایو\n/profile — پروفایل\n/help — راهنما",
        "welcome_global": "Welcome {name}! 🎉\n\n🌍 Region: *GLOBAL (Solana)*\nReferral: `{referral}`\n\n/stages — Stages\n/wallet — Link Solana wallet\n/live — Live pool\n/help — Help",
        "choose_region": "منطقه خود را انتخاب کنید:",
        "region_ir": "🇮🇷 ایران (ریال — مدیریت از ربات)",
        "region_global": "🌍 بین‌الملل (Solana — Smart Contract)",
        "region_set_ir": "✅ منطقه ایران فعال شد.",
        "region_set_global": "✅ Global region active. Locale: English.",
        "help_ir": "🏆 *فوتینو — ایران*\n\n/start — ثبت‌نام\n/region — تغییر منطقه\n/stages — مراحل\n/join — ثبت‌نام مرحله\n/predict — پیش‌بینی\n/live — لیدربورد + جایزه\n/profile — تکمیل پروفایل\n/me — وضعیت من",
        "help_global": "🏆 *Footino — Global*\n\n/start — Register\n/region — Switch region\n/stages — Stages\n/wallet — Link Solana wallet\n/predict — Predictions\n/live — Live pool + top 50\n/profile — Profile\n/me — My stats\n\n💎 Entry via Solana smart contract\n12% platform · 88% prize pool · Top 10 auto payout",
        "no_stages": "مرحله فعالی وجود ندارد.",
        "wallet_prompt": "🔗 Solana wallet address:\n/wallet <YOUR_PUBKEY>",
        "wallet_saved": "✅ Wallet linked: `{pubkey}`\n\nEnter stages via on-chain contract.\nPool: 88% prize · 12% platform fee",
        "wallet_invalid": "❌ Invalid Solana public key.",
        "profile_incomplete": "⚠️ Complete profile first: /profile",
        "live_header": "🏅 *{name}* — Live Pool",
        "pool_info": "💰 Pool: {pool} {currency}\n👥 Participants: {count}\n📊 Platform fee: {fee}%",
    },
    "en": {
        "welcome": "Welcome {name}! 🎉\n\n🌍 Region: *GLOBAL*\nReferral: `{referral}`\n\n/stages /wallet /live /help",
        "welcome_global": "Welcome {name}! 🎉\n\n🌍 Region: *GLOBAL (Solana)*\nReferral: `{referral}`",
        "choose_region": "Choose your region:",
        "region_ir": "🇮🇷 Iran (IRR — bot managed)",
        "region_global": "🌍 International (Solana contract)",
        "region_set_ir": "✅ Iran region active.",
        "region_set_global": "✅ Global region active.",
        "help_ir": "See Persian help via /help in IR mode",
        "help_global": "🏆 *Footino Global*\n\n/wallet — Link Solana\n/stages — Stages\n/predict — Predict\n/live — Live top 50 + pool\n/me — Stats",
        "no_stages": "No active stages.",
        "wallet_prompt": "Send: /wallet <SOLANA_PUBKEY>",
        "wallet_saved": "✅ Wallet: `{pubkey}`",
        "wallet_invalid": "❌ Invalid pubkey.",
        "profile_incomplete": "⚠️ Complete profile: /profile",
        "live_header": "🏅 *{name}* — Live",
        "pool_info": "💰 Pool: {pool} {currency} | 👥 {count} | Fee: {fee}%",
    },
}


def t(locale: str, key: str, **kwargs) -> str:
    lang = "fa" if locale == "fa" else "en"
    msg = MESSAGES.get(lang, MESSAGES["en"]).get(key) or MESSAGES["en"].get(key, key)
    return msg.format(**kwargs) if kwargs else msg


def locale_for_region(region: str) -> str:
    return "fa" if region == "IR" else "en"
