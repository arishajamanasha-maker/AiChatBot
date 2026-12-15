import os
import logging
from collections import defaultdict, deque

from groq import AsyncGroq
from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.environ["BOT_TOKEN"]
GROQ_API_KEY = os.environ["GROQ_API_KEY"]
MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
SYSTEM_PROMPT = os.getenv(
    "SYSTEM_PROMPT",
    "You are a helpful AI assistant. Reply in the same language the user writes in.",
)

client = AsyncGroq(api_key=GROQ_API_KEY)

# Each chat remembers its last 10 exchanges (20 messages)
history = defaultdict(lambda: deque(maxlen=20))


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Hi! Ami ekta AI chatbot. Je kono kichu jiggesh koro.\n/reset diye conversation clear korte paro."
    )


async def reset(update: Update, context: ContextTypes.DEFAULT_TYPE):
    history[update.effective_chat.id].clear()
    await update.message.reply_text("Conversation reset hoye geche.")


async def chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    user_text = update.message.text

    await context.bot.send_chat_action(chat_id, ChatAction.TYPING)
    history[chat_id].append({"role": "user", "content": user_text})

    try:
        response = await client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "system", "content": SYSTEM_PROMPT}, *history[chat_id]],
            temperature=0.7,
            max_tokens=1024,
        )
        reply = response.choices[0].message.content
        history[chat_id].append({"role": "assistant", "content": reply})
    except Exception:
        logger.exception("Groq API error")
        history[chat_id].pop()
        reply = "Sorry, ekta problem hoyeche. Ektu pore abar try koro."

    # Telegram message limit is 4096 chars
    for i in range(0, len(reply), 4000):
        await update.message.reply_text(reply[i : i + 4000])


def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("reset", reset))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, chat))
    logger.info("Bot is running...")
    app.run_polling()


if __name__ == "__main__":
    main()
