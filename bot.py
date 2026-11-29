import os
import threading
import asyncio
from flask import Flask
from google import genai
from telegram import Update
from telegram.ext import ApplicationBuilder, MessageHandler, CommandHandler, filters, ContextTypes

TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
GEMINI_KEY = os.environ["GEMINI_API_KEY"]
MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.1-flash-lite-image")

client = genai.Client(api_key=GEMINI_KEY)

SYSTEM = (
    "Ты дружелюбный помощник. Отвечай на языке пользователя. "
    "Помогай с любыми вопросами и с программированием, код давай в блоках."
)

histories = {}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Привет, я Джарвис! Я помогу тебе с заданиями по школьным предметам: математика, английский, русский и другие. Ещё могу помочь с программированием и IT: объясню по шагам, как писать код. Задай любой вопрос!.")

async def reset(update: Update, context: ContextTypes.DEFAULT_TYPE):
    histories.pop(update.effective_chat.id, None)
    await update.message.reply_text("Память очищена.")

async def answer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    text = update.message.text
    history = histories.setdefault(chat_id, [])
    history.append({"role": "user", "parts": [{"text": text}]})
    del history[:-20]
    try:
        response = await asyncio.to_thread(
            client.models.generate_content,
            model=MODEL,
            contents=history,
            config={"system_instruction": SYSTEM},
        )
        reply = response.text or "Пустой ответ, попробуй переформулировать."
    except Exception as e:
        reply = "Ошибка при обращении к Gemini. Возможно, закончился лимит. Попробуй позже."
        print(e)
    history.append({"role": "model", "parts": [{"text": reply}]})
    for i in range(0, len(reply), 4000):
        await update.message.reply_text(reply[i:i + 4000])

web = Flask(__name__)

@web.route("/")
def home():
    return "Bot is running"

def run_web():
    web.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))

if __name__ == "__main__":
    threading.Thread(target=run_web, daemon=True).start()
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("reset", reset))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, answer))
    app.run_polling()
