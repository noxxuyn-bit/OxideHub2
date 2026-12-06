from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton


def main_menu():
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton(
            "📰 𝐍𝐄𝐖𝐒",
            callback_data="menu:news",
            style="success"
        ),
        InlineKeyboardButton(
            "🎁 𝐋𝐎𝐎𝐓",
            callback_data="menu:loot",
            style="primary"
        ),
        InlineKeyboardButton(
            "🔐 𝐂𝐎𝐃𝐄𝐒",
            callback_data="menu:codes",
            style="primary"
        ),
        InlineKeyboardButton(
            "🗺 𝐌𝐀𝐏𝐒",
            callback_data="menu:maps",
            style="primary"
        ),
        InlineKeyboardButton(
            "ℹ️ 𝐀𝐁𝐎𝐔𝐓",
            callback_data="menu:about",
            style="primary"
        ),
        InlineKeyboardButton(
            "🎯 𝐌𝐈𝐒𝐒𝐈𝐎𝐍",
            callback_data="menu:mission",
            style="success"
        )
    )
    return kb


def back_menu():
    kb = InlineKeyboardMarkup()
    kb.add(
        InlineKeyboardButton(
            "⬅️ 𝐁𝐎𝐒𝐇 𝐌𝐄𝐍𝐘𝐔",
            callback_data="menu:home",
            style="primary"
        )
    )
    return kb
