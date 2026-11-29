import os
import threading
import asyncio
import io
import urllib.parse
import urllib.request
import json
from flask import Flask
from google import genai
from telegram import Update
from telegram.ext import ApplicationBuilder, MessageHandler, CommandHandler, filters, ContextTypes

TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
GEMINI_KEY = os.environ["GEMINI_API_KEY"]
MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")

client = genai.Client(api_key=GEMINI_KEY)

SYSTEM = (
   "Ты дружелюбный помощник. Отвечай на языке пользователя. "
     "Помогай с любыми вопросами и с программированием, код давай в блоках "
)

histories = {}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Привет, я Джарвис! Я помогу тебе с заданиями по школьным предметам: математика, английский, русский и другие. Ещё могу помочь с программированием и IT: объясняю код, ищу ошибки.")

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

def generate_image_bytes(prompt: str) -> bytes:
    url = (
        "https://image.pollinations.ai/prompt/"
        + urllib.parse.quote(prompt)
        + "?width=1024&height=1024&nologo=true"
    )
    req = urllib.request.Request(url, headers={"User-Agent":"telegram-bot"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()

async def image_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    prompt = " ".join(context.args).strip()
    if not prompt:
        await update.message.reply_text("Напиши так: /image кот в космосе")
        return
    await update.message.reply_text("Рисую...")
    try:
        data = await asyncio.to_thread(generate_image_bytes, prompt)
        await update.message.reply_photo(photo=io.BytesIO(data), caption=prompt[:200])
    except Exception as e:
        print(e)
        await update.message.reply_text("Не получилось нарисовать картинку, попробуй позже.")

if __name__ == "__main__":
   def search_music(query: str):
    url = (
        "https://itunes.apple.com/search?term="
        + urllib.parse.quote(query)
        + "&media=music&limit=3"
    )
    req = urllib.request.Request(url, headers={"User-Agent": "telegram-bot"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.loads(r.read().decode("utf-8"))
    return data.get("results", [])

async def music_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = " ".join(context.args).strip()
    if not query:
        await update.message.reply_text("Напиши так: /music imagine dragons")
        return
    try:
        tracks = await asyncio.to_thread(search_music, query)
    except Exception as e:
        print(e)
        await update.message.reply_text("Не получилось найти музыку, попробуй позже.")
        return
    if not tracks:
        await update.message.reply_text("Ничего не нашла по этому запросу.")
        return
    lines = []
    for t in tracks:
        name = t.get("trackName", "Без названия")
        artist = t.get("artistName", "")
        preview = t.get("previewUrl", "")
        lines.append(f"{name} — {artist}\n{preview}")
    await update.message.reply_text(«\n\n».join(lines))
    threading.Thread(target=run_web, daemon=True).start()
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("reset", reset))
    app.add_handler(CommandHandler("image", image_cmd))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, answer))
    app.run_polling()
