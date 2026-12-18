import os
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters

TOKEN = os.getenv("BOT_TOKEN")
RADIO_URL = os.getenv("RADIO_URL", "")
DONATE_URL = os.getenv("DONATE_URL", "")
MENU = ReplyKeyboardMarkup([
    ["🎧 Слухати радіо", "🎵 Замовити пісню"],
    ["🎤 Передати привіт", "💰 Підтримати радіо"],
    ["🎶 Зараз звучить", "❓ Допомога"]
], resize_keyboard=True)
WELCOME = ("🎄 Вітаємо на Новорічному Херсон Радіо! 🇺🇦\n\n"
           "🎅 Тут панує святковий настрій!\n"
           "🎶 Слухай новорічну та різдвяну музику.\n"
           "🎵 Замовляй улюблені пісні.\n"
           "🎤 Передавай привітання друзям.\n"
           "🎁 Підтримуй наше радіо донатами.\n"
           "✨ Разом створимо незабутню новорічну атмосферу!\n"
           "🎧 Нехай свято звучить у кожному домі!")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(WELCOME, reply_markup=MENU)

async def action(update: Update, context: ContextTypes.DEFAULT_TYPE, key: str):
    if key == "listen":
        msg = "🎧 Слухати ефір: " + RADIO_URL if RADIO_URL else "🎧 Посилання на ефір ще налаштовується."
    elif key == "donate":
        msg = "💰 Підтримати радіо: " + DONATE_URL if DONATE_URL else "💰 Посилання для підтримки ще налаштовується."
    elif key == "greetings":
        context.user_data["awaiting_greeting"] = True
        msg = "🎤 Напиши привітання одним повідомленням. Воно буде збережене для ведучого. Не надсилай особисті дані."
    elif key == "request":
        msg = "🎵 Замовлення пісень підключимо до перевіреного каталогу AzuraCast."
    elif key == "nowplaying":
        msg = "🎶 Дані про поточну пісню з’являться після підключення радіо."
    else:
        msg = "❓ Обери кнопку в меню або напиши /start."
    await update.message.reply_text(msg, reply_markup=MENU)

async def command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    key = update.message.text.split()[0].split('@')[0].lstrip('/').lower()
    await action(update, context, key)

async def text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    t = update.message.text.strip()
    mapping = {"🎧 Слухати радіо": "listen", "🎵 Замовити пісню": "request", "🎤 Передати привіт": "greetings", "💰 Підтримати радіо": "donate", "🎶 Зараз звучить": "nowplaying", "❓ Допомога": "help"}
    if t in mapping:
        context.user_data.pop("awaiting_greeting", None)
        await action(update, context, mapping[t])
    elif context.user_data.pop("awaiting_greeting", False):
        if len(t) > 500:
            await update.message.reply_text("Будь ласка, скороти привітання до 500 символів.", reply_markup=MENU)
            return
        print(f"GREETING chat={update.effective_chat.id}: {t}")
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
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text))
    print("Бот працює. Для зупинки натисни Ctrl+C.")
    app.run_polling()

if __name__ == "__main__":
    main()
