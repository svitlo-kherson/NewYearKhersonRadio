import json
import os
from datetime import datetime
import httpx
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton, WebAppInfo
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters

TOKEN = os.getenv("BOT_TOKEN")
RADIO_URL = os.getenv("RADIO_URL", "https://svitlo-kherson.github.io/NewYearKhersonRadio/")
DONATE_URL = os.getenv("DONATE_URL", "")
ADMIN_CHAT_ID = os.getenv("ADMIN_CHAT_ID", "")
AZURACAST_API_URL = os.getenv("AZURACAST_API_URL", "").rstrip("/")
STATION_SHORTCODE = os.getenv("STATION_SHORTCODE", "")

# Кнопка «🎧 Слухати радіо» відкриває Mini App прямо всередині Telegram
MENU = ReplyKeyboardMarkup([
    [
        KeyboardButton("🎧 Слухати радіо", web_app=WebAppInfo(url=RADIO_URL)),
        KeyboardButton("🎵 Замовити пісню"),
    ],
    [KeyboardButton("🎤 Передати привіт"), KeyboardButton("💰 Підтримати радіо")],
    [KeyboardButton("🎶 Зараз звучить"), KeyboardButton("❓ Допомога")],
], resize_keyboard=True)

WELCOME = (
    "🎄 Вітаємо на Новорічному Херсон Радіо! 🇺🇦\n\n"
    "🎅 Тут панує святковий настрій!\n"
    "🎶 Слухай новорічну та різдвяну музику.\n"
    "🎵 Замовляй улюблені пісні.\n"
    "🎤 Передавай привітання друзям.\n"
    "🎁 Підтримуй наше радіо донатами.\n"
    "✨ Разом створимо незабутню новорічну атмосферу!\n"
    "🎧 Нехай свято звучить у кожному домі!"
)


async def save_greeting(context: ContextTypes.DEFAULT_TYPE, chat_id: int, text: str, source: str = "bot"):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_line = f"[{ts}] GREETING ({source}) chat={chat_id}: {text}\n"
    print(log_line, end="")
    with open("greetings.log", "a", encoding="utf-8") as f:
        f.write(log_line)

    if ADMIN_CHAT_ID:
        try:
            await context.bot.send_message(
                chat_id=int(ADMIN_CHAT_ID),
                text=f"📨 Нове привітання ({source}, chat {chat_id}):\n\n{text}",
            )
        except Exception as e:
            print(f"ADMIN FORWARD ERROR: {e}")


async def fetch_now_playing() -> str:
    if not AZURACAST_API_URL or not STATION_SHORTCODE:
        return "🎶 Дані про поточну пісню з’являться після підключення радіо."
    url = f"{AZURACAST_API_URL}/api/nowplaying/{STATION_SHORTCODE}"
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            data = resp.json()
        song = data.get("now_playing", {}).get("song", {})
        artist = song.get("artist", "")
        title = song.get("title", "")
        listeners = data.get("listeners", {}).get("current", 0)
        track = f"{artist} — {title}".strip(" —") or "Без назви"
        return f"🎶 Зараз звучить:\n**{track}**\n👥 Слухачів онлайн: {listeners}"
    except Exception as e:
        print(f"NOWPLAYING ERROR: {e}")
        return "⚠️ Не вдалося отримати назву поточної пісні. Спробуй трохи пізніше."


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(WELCOME, reply_markup=MENU)


async def action(update: Update, context: ContextTypes.DEFAULT_TYPE, key: str):
    parse_mode = None
    if key == "listen":
        msg = f"🎧 Слухати ефір: {RADIO_URL}"
    elif key == "donate":
        msg = f"💰 Підтримати радіо: {DONATE_URL}" if DONATE_URL else "💰 Посилання для підтримки ще налаштовується."
    elif key == "greetings":
        context.user_data["awaiting_greeting"] = True
        msg = "🎤 Напиши привітання одним повідомленням (до 500 символів). Воно буде збережене для ведучого. Не надсилай особисті дані."
    elif key == "request":
        msg = "🎵 Замовлення пісень підключимо до перевіреного каталогу AzuraCast."
    elif key == "nowplaying":
        msg = await fetch_now_playing()
        parse_mode = "Markdown"
    else:
        msg = "❓ Обери кнопку в меню або напиши /start."
    await update.message.reply_text(msg, reply_markup=MENU, parse_mode=parse_mode)


async def command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    key = update.message.text.split()[0].split("@")[0].lstrip("/").lower()
    await action(update, context, key)


async def web_app_data(update: Update, context: ContextTypes.DEFAULT_TYPE):
    raw = update.effective_message.web_app_data.data
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        await update.message.reply_text("⚠️ Не вдалося обробити дані з плеєра.", reply_markup=MENU)
        return

    if payload.get("type") == "greeting":
        greeting_text = str(payload.get("text", "")).strip()
        if not greeting_text:
            await update.message.reply_text("Повідомлення порожнє.", reply_markup=MENU)
            return
        if len(greeting_text) > 500:
            await update.message.reply_text("Будь ласка, скороти привітання до 500 символів.", reply_markup=MENU)
            return
        await save_greeting(context, update.effective_chat.id, greeting_text, source="miniapp")
        await update.message.reply_text("✅ Дякуємо! Привітання з плеєра передано ведучому.", reply_markup=MENU)


async def text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    t = update.message.text.strip()
    mapping = {
        "🎧 Слухати радіо": "listen",
        "🎵 Замовити пісню": "request",
        "🎤 Передати привіт": "greetings",
        "💰 Підтримати радіо": "donate",
        "🎶 Зараз звучить": "nowplaying",
        "❓ Допомога": "help",
    }
    if t in mapping:
        context.user_data.pop("awaiting_greeting", None)
        await action(update, context, mapping[t])
    elif context.user_data.get("awaiting_greeting", False):
        if len(t) > 500:
            await update.message.reply_text(
                f"Будь ласка, скороти привітання до 500 символів (зараз {len(t)}).",
                reply_markup=MENU,
            )
            return
        context.user_data.pop("awaiting_greeting", None)
        await save_greeting(context, update.effective_chat.id, t, source="bot")
        await update.message.reply_text("✅ Дякуємо! Привітання передано в журнал ведучого.", reply_markup=MENU)
    else:
        await update.message.reply_text("Обери дію з меню 🎄", reply_markup=MENU)


def main():
    if not TOKEN:
        raise SystemExit("Задай змінну середовища BOT_TOKEN. Не додавай токен у GitHub!")
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    for name in ("listen", "request", "greetings", "donate", "nowplaying", "help"):
        app.add_handler(CommandHandler(name, command))
    app.add_handler(MessageHandler(filters.StatusUpdate.WEB_APP_DATA, web_app_data))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text))
    print("Бот працює. Для зупинки натисни Ctrl+C.")
    app.run_polling()


if __name__ == "__main__":
    main()