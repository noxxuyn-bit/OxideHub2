import os
import logging
import threading
import telebot
from flask import Flask, jsonify

from dotenv import load_dotenv
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton, BotCommand, BotCommandScopeChat, MenuButtonWebApp, WebAppInfo

import database as db
from keyboards.main_menu import main_menu, back_menu

load_dotenv(".env", override=True)

TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
CHANNEL = os.getenv("CHANNEL_USERNAME", "@oxideIslandUz").strip()
WEB_APP_URL = "https://noxxuyn-bit.github.io/OxideIsland/"

if not TOKEN or ":" not in TOKEN:
    raise RuntimeError("BOT_TOKEN .env faylida noto'g'ri!")

bot = telebot.TeleBot(TOKEN)
db.init_db()
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s"
)

admin_states = {}

def is_admin(user_id):
    return user_id == ADMIN_ID or db.is_admin(user_id)

def home(chat_id):
    bot.send_message(
        chat_id,
        "🎮 <b>OXIDE HUB</b>\n"
        "━━━━━━━━━━━━━━━━━━\n"
        "Oxide Survival Island community markazi.\n\n"
        "Kerakli bo'limni tanlang:",
        parse_mode="HTML",
        reply_markup=main_menu()
    )

def source_button(message_id):
    kb = InlineKeyboardMarkup()
    username = CHANNEL.lstrip("@")
    kb.add(InlineKeyboardButton(
        "📢 ASL KANALDAGI POST",
        url=f"https://t.me/{username}/{message_id}"
    ))
    return kb

def media_file(message):
    if message.content_type == "photo" and message.photo:
        return message.photo[-1].file_id
    if message.content_type == "video" and message.video:
        return message.video.file_id
    if message.content_type == "document" and message.document:
        return message.document.file_id
    if message.content_type == "animation" and message.animation:
        return message.animation.file_id
    return None

def show_news(chat_id):
    posts = db.latest_news(3)

    if not posts:
        bot.send_message(
            chat_id,
            "📰 Hozircha yangiliklar yo'q.\n"
            "Kanalga yangi post joylangandan keyin shu yerda ko'rinadi.",
            reply_markup=back_menu()
        )
        return

    bot.send_message(
        chat_id,
        "📰 <b>OXIDE NEWS — SO'NGGI 3 YANGILIK</b>",
        parse_mode="HTML"
    )

    for post in posts:
        caption = post["text"] or "📰 Oxide yangiligi"
        caption = caption[:950]

        markup = source_button(post["message_id"])
        kind = post["content_type"]
        fid = post["file_id"]

        try:
            if kind == "photo" and fid:
                bot.send_photo(chat_id, fid, caption=caption,
                               reply_markup=markup)
            elif kind == "video" and fid:
                bot.send_video(chat_id, fid, caption=caption,
                               reply_markup=markup)
            elif kind == "document" and fid:
                bot.send_document(chat_id, fid, caption=caption,
                                  reply_markup=markup)
            elif kind == "animation" and fid:
                bot.send_animation(chat_id, fid, caption=caption,
                                   reply_markup=markup)
            else:
                bot.send_message(
                    chat_id, caption,
                    reply_markup=markup,
                    disable_web_page_preview=False
                )
        except Exception:
            logging.exception("NEWS post yuborilmadi: %s", post["id"])
            bot.send_message(
                chat_id, caption, reply_markup=markup
            )

    bot.send_message(
        chat_id, "━━━━━━━━━━━━━━━━━━\nOXIDE HUB",
        reply_markup=back_menu()
    )

def show_loot(chat_id, limit=30, heading='LOOT KATALOGI'):
    items = db.get_loot(limit)

    if not items:
        bot.send_message(
            chat_id, "🎁 Hozircha loot ma'lumotlari yo'q.",
            reply_markup=back_menu()
        )
        return

    kb = InlineKeyboardMarkup()
    for item in items:
        title = f"🎁 #{item['id']} | {item['server']} | {item['location']}"
        kb.add(InlineKeyboardButton(
            title[:60], callback_data=f"loot:view:{item['id']}"
        ))
    kb.add(InlineKeyboardButton("⬅️ 𝐁𝐎𝐒𝐇 𝐌𝐄𝐍𝐘𝐔", callback_data="menu:home", style="primary"))
    bot.send_message(
        chat_id, f"🎁 <b>{heading}</b>\nKerakli ma'lumotni tanlang:",
        parse_mode="HTML", reply_markup=kb
    )

def show_loot_item(chat_id, item_id):
    item = db.get_loot_by_id(item_id)
    if not item:
        bot.send_message(chat_id, "Loot topilmadi.")
        return

    text = (
        f"🎁 <b>LOOT #{item['id']}</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"🖥 Server: <b>{item['server']}</b>\n"
        f"🗺 Xarita: <b>{item['map_name']}</b>\n"
        f"📍 Joylashuv: <b>{item['location']}</b>\n"
        f"🔐 Eshik kodi: <code>{item['door_code'] or 'Ko‘rsatilmagan'}</code>\n\n"
        f"📝 {item['description'] or 'Izoh yo‘q'}"
    )

    kb = back_menu()
    if item["photo_id"]:
        bot.send_photo(
            chat_id, item["photo_id"], caption=text,
            parse_mode="HTML", reply_markup=kb
        )
    else:
        bot.send_message(
            chat_id, text, parse_mode="HTML", reply_markup=kb
        )

# OXIDE_NEWLOOT_NOTIFY_V1
def notify_new_loot(item_id):
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton(
        "🎁 KO'RISH",
        callback_data=f"newloot:view:{item_id}",
        style="success"
    ))

    text = (
        "🎁 <b>YANGI LOOT JOYLANDI!</b>\n\n"
        "Yangi loot joylandi, ko'rishingiz mumkin 🏝️✅"
    )

    sent = 0
    for user_id in db.get_user_ids():
        try:
            bot.send_message(
                user_id,
                text,
                parse_mode="HTML",
                reply_markup=kb
            )
            sent += 1
        except Exception:
            logging.warning(
                "Xabarnoma yuborilmadi: user_id=%s",
                user_id
            )

    return sent


@bot.message_handler(commands=["start"])
def start(message):
    if message.chat.type == "private":
        db.register_user(
            message.from_user.id,
            message.from_user.first_name or "",
            message.from_user.username or ""
        )
        db.set_broadcast_optout(message.from_user.id, False)
    home(message.chat.id)


@bot.message_handler(commands=["stopads"])
def stop_ads(message):
    if message.chat.type == "private":
        db.set_broadcast_optout(message.from_user.id, True)
        bot.reply_to(message, "✅ Reklama xabarlari to‘xtatildi. Qayta yoqish uchun /start bosing.")

@bot.message_handler(commands=["help"])
def help_command(message):
    bot.send_message(
        message.chat.id,
        "📖 OXIDE HUB YORDAM\n\n"
        "/start — Botni boshlash\n"
        "/help — Yordam\n"
        "/info — Bot haqida\n"
        "/profil — Profilim\n"
        "/newloot — Oxirgi 5 ta yangi LOOT"
    )


@bot.message_handler(commands=["info"])
def info_command(message):
    bot.send_message(
        message.chat.id,
        "🎮 OXIDE HUB\n"
        "Oxide Survival Island community boti.\n"
        "📰 Yangiliklar: @oxideIslandUz"
    )


@bot.message_handler(commands=["profil"])
def profile_command(message):
    user = message.from_user
    username = "@" + user.username if user.username else "Mavjud emas"
    bot.send_message(
        message.chat.id,
        "👤 PROFILINGIZ\n"
        f"Ism: {user.first_name or 'Noma’lum'}\n"
        f"Username: {username}\n"
        f"Telegram ID: {user.id}"
    )


@bot.message_handler(commands=["newloot"])
def newloot_command(message):
    show_loot(
        message.chat.id,
        limit=5,
        heading="SO'NGGI 5 TA YANGI LOOT"
    )

@bot.message_handler(commands=["admin"])
def admin(message):
    uid = message.from_user.id
    if not is_admin(uid):
        bot.reply_to(message, "⛔ Sizda admin ruxsati yo‘q.")
        return

    kb = InlineKeyboardMarkup(row_width=1)
    kb.add(
        InlineKeyboardButton("➕ 𝐋𝐎𝐎𝐓 𝐐𝐎'𝐒𝐇𝐈𝐒𝐇", callback_data="admin:addloot", style="success"),
        InlineKeyboardButton("📋 𝐋𝐎𝐎𝐓𝐋𝐀𝐑𝐍𝐈 𝐁𝐎𝐒𝐇𝐐𝐀𝐑𝐈𝐒𝐇", callback_data="admin:listloot", style="primary"),
        InlineKeyboardButton("📢 REKLAMA YUBORISH", callback_data="admin:broadcast", style="success")
    )

    if uid == ADMIN_ID:
        kb.add(
            InlineKeyboardButton("➕ ADMIN QO‘SHISH", callback_data="admin:add", style="success"),
            InlineKeyboardButton("👥 ADMINLAR RO‘YXATI", callback_data="admin:listadmins", style="primary")
        )

    kb.add(InlineKeyboardButton("⬅️ BOSH MENYU", callback_data="menu:home"))
    bot.send_message(
        message.chat.id,
        "🛠 <b>𝐎𝐗𝐈𝐃𝐄 𝐇𝐔𝐁 | 𝐀𝐃𝐌𝐈𝐍</b>\n━━━━━━━━━━━━━━━━━━\n𝐁𝐎𝐒𝐇𝐐𝐀𝐑𝐔𝐕 𝐏𝐀𝐍𝐄𝐋𝐈",
        parse_mode="HTML",
        reply_markup=kb
    )
@bot.message_handler(commands=["cancel"])
def cancel(message):
    admin_states.pop(message.from_user.id, None)
    bot.send_message(message.chat.id, "❌ Amal bekor qilindi.")

@bot.channel_post_handler(
    content_types=["text", "photo", "video", "document", "animation", "audio"]
)
def channel_post(message):
    username = (message.chat.username or "").lower()
    expected = CHANNEL.lstrip("@").lower()

    if username != expected:
        return

    text = message.text or message.caption or ""
    file_id = media_file(message)

    db.save_news(
        message.message_id,
        message.content_type,
        text,
        file_id,
        message.date
    )
    logging.info("Yangi kanal posti saqlandi: %s", message.message_id)


# OXIDE_MISSION_SYSTEM_V1
def show_missions(chat_id, user_id):
    done = db.mission_is_done(user_id, "channel_join")
    status = "✅ BAJARILGAN" if done else "⏳ BAJARILMAGAN"

    text = (
        "🎯 <b>OXIDE MISSIONS</b>\n\n"
        "📢 <b>Rasmiy kanalga obuna bo‘ling</b>\n"
        f"Holati: <b>{status}</b>"
    )

    kb = InlineKeyboardMarkup(row_width=1)

    if not done:
        kb.add(InlineKeyboardButton(
            "📢 KANALGA O‘TISH",
            url="https://t.me/" + CHANNEL.lstrip("@")
        ))
        kb.add(InlineKeyboardButton(
            "🔄 TEKSHIRISH",
            callback_data="mission:check:channel"
        ))

    kb.add(InlineKeyboardButton(
        "⬅️ BOSH MENYU",
        callback_data="menu:home",
        style="primary"
    ))

    bot.send_message(chat_id, text, parse_mode="HTML", reply_markup=kb)

@bot.callback_query_handler(func=lambda c: True)
def callbacks(call):
    data = call.data or ""
    uid = call.from_user.id
    chat_id = call.message.chat.id

    try:
        bot.answer_callback_query(call.id)
    except Exception:
        pass

    if data == "menu:home":
        home(chat_id)

    elif data == "menu:news":
        show_news(chat_id)

    elif data == "menu:loot":
        show_loot(chat_id)

    elif data == "menu:codes":
        items = [x for x in db.get_loot() if x["door_code"]]
        if not items:
            bot.send_message(chat_id, "🔐 Hozircha kodlar mavjud emas.",
                             reply_markup=back_menu())
        else:
            text = "🔐 <b>EShIK KODLARI</b>\n\n"
            for x in items:
                text += (
                    f"🖥 Server: <b>{x['server']}</b>\n"
                    f"📍 Joy: {x['location']}\n"
                    f"🔑 Kod: <code>{x['door_code']}</code>\n\n"
                )
            bot.send_message(chat_id, text[:4000],
                             parse_mode="HTML", reply_markup=back_menu())

    elif data == "menu:maps":
        show_loot(chat_id)

    elif data == "menu:mission":
        show_missions(chat_id, uid)

    elif data == "mission:check:channel":
        try:
            member = bot.get_chat_member(CHANNEL, uid)
            if member.status in ("member", "administrator", "creator"):
                db.complete_mission(uid, "channel_join")
                bot.send_message(
                    chat_id,
                    "🎉 <b>MISSION BAJARILDI!</b>\\n"
                    "Rasmiy kanalga obuna tasdiqlandi.",
                    parse_mode="HTML"
                )
            else:
                bot.send_message(
                    chat_id,
                    "⏳ Hali kanalga obuna bo‘lmagansiz. "
                    "Obuna bo‘lib, qayta tekshiring."
                )
        except Exception:
            logging.exception("Mission tekshiruvida xato")
            bot.send_message(
                chat_id,
                "⚠️ Obunani tekshirib bo‘lmadi. "
                "Bot kanalda administrator ekanini tekshiring."
            )
        show_missions(chat_id, uid)

    elif data == "menu:about":
        bot.send_message(
            chat_id,
            "🎮 <b>OXIDE HUB</b>\n"
            "Oxide Survival Island o'yinchilari uchun community bot.\n"
            "📰 NEWS: @oxideIslandUz",
            parse_mode="HTML", reply_markup=back_menu()
        )

    elif data.startswith("newloot:view:"):
        try:
            show_loot_item(
                chat_id,
                int(data.rsplit(":", 1)[1])
            )
        except ValueError:
            bot.send_message(chat_id, "Noto'g'ri LOOT ID.")

    elif data.startswith("loot:view:"):
        try:
            show_loot_item(chat_id, int(data.rsplit(":", 1)[1]))
        except ValueError:
            pass

    elif data == "admin:broadcast":
        if not is_admin(uid):
            return
        admin_states[uid] = {"step": "broadcast_content", "data": {}}
        bot.send_message(
            chat_id,
            "📢 Reklama matni yoki media xabarini yuboring.\n"
            "Bekor qilish: /cancel"
        )

    elif data == "admin:broadcast_confirm":
        if not is_admin(uid) or uid != ADMIN_ID:
            return
        state = admin_states.get(uid)
        if not state or state.get("step") != "broadcast_confirm":
            bot.send_message(chat_id, "❌ Reklama tasdiqlash holati topilmadi.")
            return

        source_chat = state["data"]["source_chat"]
        source_message = state["data"]["source_message"]
        admin_states.pop(uid, None)

        users = db.get_broadcast_user_ids()
        sent = 0
        failed = 0
        status = bot.send_message(chat_id, "⏳ Reklama yuborilmoqda...")

        for target_id in users:
            try:
                bot.copy_message(
                    target_id,
                    source_chat,
                    source_message
                )
                sent += 1
            except Exception:
                failed += 1
            __import__("time").sleep(0.05)

        bot.edit_message_text(
            "📢 <b>REKLAMA YAKUNLANDI</b>\n\n"
            f"✅ Yuborildi: <b>{sent}</b>\n"
            f"⚠️ Yuborilmadi: <b>{failed}</b>\n"
            f"👥 Jami: <b>{len(users)}</b>",
            chat_id,
            status.message_id,
            parse_mode="HTML"
        )

    elif data == "admin:broadcast_cancel":
        if not is_admin(uid):
            return
        admin_states.pop(uid, None)
        bot.send_message(chat_id, "❌ Reklama bekor qilindi.")

    elif data == "admin:add":
        if uid != ADMIN_ID:
            return
        admin_states[uid] = {"step": "admin_add_id", "data": {}}
        bot.send_message(
            chat_id,
            "➕ Yangi adminning Telegram ID raqamini yuboring.\nBekor qilish: /cancel"
        )

    elif data == "admin:listadmins":
        if uid != ADMIN_ID:
            return
        admins = db.get_admins()
        if not admins:
            bot.send_message(chat_id, "Hozircha qo‘shimcha adminlar yo‘q.")
        else:
            bot.send_message(chat_id, "👥 <b>ADMINLAR RO‘YXATI</b>", parse_mode="HTML")
            for admin_id in admins:
                kb = InlineKeyboardMarkup()
                kb.add(InlineKeyboardButton(
                    "➖ ADMINNI O‘CHIRISH",
                    callback_data=f"admin:remove:{admin_id}",
                    style="danger"
                ))
                bot.send_message(
                    chat_id,
                    f"🆔 <code>{admin_id}</code>",
                    parse_mode="HTML",
                    reply_markup=kb
                )

    elif data.startswith("admin:remove:"):
        if uid != ADMIN_ID:
            return
        try:
            target_id = int(data.rsplit(":", 1)[1])
            if target_id == ADMIN_ID:
                bot.send_message(chat_id, "⛔ Asosiy adminni o‘chirib bo‘lmaydi.")
            else:
                removed = db.remove_admin(target_id)
                bot.send_message(
                    chat_id,
                    "✅ Admin o‘chirildi." if removed else "Admin topilmadi."
                )
        except ValueError:
            bot.send_message(chat_id, "Noto‘g‘ri admin ID.")

    elif data == "admin:addloot":
        if not is_admin(uid):
            return
        admin_states[uid] = {"step": "server", "data": {}}
        bot.send_message(chat_id, "🖥 Server raqamini yuboring. Masalan: #345")

    elif data == "admin:listloot":
        if not is_admin(uid):
            return
        items = db.get_loot()
        if not items:
            bot.send_message(chat_id, "Lootlar hali qo'shilmagan.")
            return
        for item in items:
            kb = InlineKeyboardMarkup()
            kb.add(InlineKeyboardButton(
                f"🗑 𝐎'𝐂𝐇𝐈𝐑𝐈𝐒𝐇 #{item['id']}", 
                callback_data=f"admin:delete:{item['id']}",
                style="danger"
            ))
            bot.send_message(
                chat_id,
                f"🎁 #{item['id']} | {item['server']} | "
                f"{item['map_name']} | {item['location']}",
                reply_markup=kb
            )

    elif data.startswith("admin:delete:"):
        if not is_admin(uid):
            return
        try:
            item_id = int(data.rsplit(":", 1)[1])
            ok = db.delete_loot(item_id)
            bot.send_message(chat_id, "✅ O'chirildi." if ok else "Topilmadi.")
        except ValueError:
            bot.send_message(chat_id, "Noto'g'ri ID.")

@bot.message_handler(
    func=lambda m: m.from_user and m.from_user.id in admin_states,
    content_types=["text", "photo", "video", "document", "animation", "audio", "voice", "video_note", "sticker"]
)
def admin_input(message):
    uid = message.from_user.id
    if not is_admin(uid):
        admin_states.pop(uid, None)
        return

    state = admin_states[uid]
    step = state["step"]
    data = state["data"]

    if step == "broadcast_content":
        state["data"] = {
            "source_chat": message.chat.id,
            "source_message": message.message_id
        }
        state["step"] = "broadcast_confirm"

        try:
            bot.copy_message(
                message.chat.id,
                message.chat.id,
                message.message_id
            )
        except Exception:
            admin_states.pop(uid, None)
            bot.reply_to(message, "❌ Bu xabarni oldindan ko‘rsatib bo‘lmadi.")
            return

        kb = InlineKeyboardMarkup(row_width=1)
        kb.add(
            InlineKeyboardButton(
                "✅ BARCHAGA YUBORISH",
                callback_data="admin:broadcast_confirm",
                style="success"
            ),
            InlineKeyboardButton(
                "❌ BEKOR QILISH",
                callback_data="admin:broadcast_cancel",
                style="danger"
            )
        )
        bot.send_message(
            message.chat.id,
            "👆 <b>REKLAMA KO‘RINISHI</b>\n\n"
            "Shu xabarni reklama olishga rozilik bildirgan foydalanuvchilarga yuboraymi?",
            parse_mode="HTML",
            reply_markup=kb
        )
        return

    if step == "admin_add_id":
        if message.content_type != "text":
            bot.reply_to(message, "Faqat raqamli Telegram ID yuboring.")
            return

        try:
            target_id = int(message.text.strip())
            if target_id <= 0:
                raise ValueError
        except ValueError:
            bot.reply_to(message, "❌ ID noto‘g‘ri. Raqamli Telegram ID yuboring.")
            return

        if target_id == ADMIN_ID:
            admin_states.pop(uid, None)
            bot.reply_to(message, "Bu foydalanuvchi allaqachon asosiy admin.")
            return

        added = db.add_admin(target_id)
        admin_states.pop(uid, None)
        bot.reply_to(
            message,
            "✅ Yangi admin qo‘shildi." if added else "ℹ️ Bu ID allaqachon admin."
        )
        return

    if step == "photo":
        if message.content_type == "photo":
            data["photo"] = message.photo[-1].file_id
        elif (message.text or "").strip().lower() == "/skip":
            data["photo"] = None
        else:
            bot.reply_to(message, "Rasm yuboring yoki /skip yozing.")
            return

        item_id = db.add_loot(
            data["server"], data["map"], data["location"],
            data["code"], data["description"], data["photo"]
        )
        admin_states.pop(uid, None)

        sent = notify_new_loot(item_id)
        bot.reply_to(
            message,
            "✅ Loot muvaffaqiyatli saqlandi!\n"
            f"📢 Xabarnoma {sent} ta foydalanuvchiga yuborildi."
        )
        return

    if message.content_type != "text":
        bot.reply_to(message, "Iltimos, matn yuboring.")
        return

    value = message.text.strip()
    if not value:
        bot.reply_to(message, "Bo'sh bo'lmasin. Qayta yuboring.")
        return

    if step == "server":
        data["server"] = value
        state["step"] = "map"
        bot.reply_to(message, "🗺 Xarita nomini yuboring:")
    elif step == "map":
        data["map"] = value
        state["step"] = "location"
        bot.reply_to(message, "📍 Joylashuvni yuboring. Masalan: E5")
    elif step == "location":
        data["location"] = value
        state["step"] = "code"
        bot.reply_to(message, "🔐 Eshik kodini yuboring yoki /skip:")
    elif step == "code":
        data["code"] = "" if value.lower() == "/skip" else value
        state["step"] = "description"
        bot.reply_to(message, "📝 Loot haqida izoh yuboring:")
    elif step == "description":
        data["description"] = value
        state["step"] = "photo"
        bot.reply_to(message, "📸 Loot rasmini yuboring yoki /skip:")

def setup_commands():
    public_commands = [
        BotCommand("start", "Botni boshlash"),
        BotCommand("help", "Yordam"),
        BotCommand("info", "Bot haqida"),
        BotCommand("profil", "Profilim"),
        BotCommand("newloot", "Oxirgi 5 ta yangi LOOT"),
    ]
    bot.set_my_commands(public_commands)

    if ADMIN_ID:
        admin_commands = public_commands + [
            BotCommand("admin", "Admin panel"),
        ]
        bot.set_my_commands(
            admin_commands,
            scope=BotCommandScopeChat(chat_id=ADMIN_ID)
        )



    # OXIDE_MINI_APP_MENU_V1
    bot.set_chat_menu_button(
        menu_button=MenuButtonWebApp(
            text="OXIDE ISLAND",
            web_app=WebAppInfo(url=WEB_APP_URL)
        )
    )


def run_bot():
    try:
        setup_commands()
        print('Telegram buyruqlari sozlandi!')
    except Exception:
        logging.exception('Buyruqlar menyusini sozlashda xato')
    print("OXIDE HUB ISHGA TUSHDI!")
    print("BOT: @oxideIslandBot")
    print("CHANNEL:", CHANNEL)
    bot.infinity_polling(
        skip_pending=True,
        timeout=30,
        long_polling_timeout=30,
        allowed_updates=["message", "callback_query", "channel_post"]
    )


app = Flask(__name__)
_bot_thread = None
_bot_lock = threading.Lock()

@app.route("/")
def health():
    return "OXIDE HUB BOT IS ONLINE", 200

@app.route("/health")
def health_check():
    return jsonify({"status": "ok", "bot": "OxideHub2"}), 200

def start_bot_once():
    global _bot_thread
    with _bot_lock:
        if _bot_thread is None or not _bot_thread.is_alive():
            _bot_thread = threading.Thread(
                target=run_bot,
                name="oxide-telegram-bot",
                daemon=True
            )
            _bot_thread.start()

# Gunicorn imports this module to start the service.
start_bot_once()

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "5000"))
    )

