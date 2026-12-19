import os
import logging
from pathlib import Path
from threading import Thread

import telebot
from telebot import types
from flask import Flask, jsonify

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("primium-safe")

TOKEN = os.getenv("BOT_TOKEN", "").strip()
OWNER_ID = int(os.getenv("OWNER_ID", "0"))
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "10"))
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "uploads"))
ALLOWED_EXTENSIONS = {".py", ".js", ".zip"}

if not TOKEN:
    raise RuntimeError("BOT_TOKEN is missing. Set it in Render Environment.")
if OWNER_ID <= 0:
    raise RuntimeError("OWNER_ID is missing or invalid.")

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
bot = telebot.TeleBot(TOKEN, parse_mode="HTML")
app = Flask(__name__)

@app.get("/")
def home():
    return jsonify(status="ok", service="PRIMIUM safe file bot")

@app.get("/health")
def health():
    return jsonify(status="healthy")

def run_web():
    port = int(os.getenv("PORT", "10000"))
    app.run(host="0.0.0.0", port=port)

@bot.message_handler(commands=["start"])
def start(message):
    bot.reply_to(
        message,
        "<b>PRIMIUM FILE BOT</b>\n\n"
        "Send a .py, .js, or .zip file to store it.\n"
        "Files are stored only; this safe build does NOT execute uploaded code "
        "or install packages.\n\n"
        "/myfiles - list your stored files\n"
        "/help - show help"
    )

@bot.message_handler(commands=["help"])
def help_command(message):
    bot.reply_to(message, "Send a .py, .js, or .zip document (max "
                  f"{MAX_UPLOAD_MB} MB). Uploaded code is stored, never executed.")

def user_dir(user_id: int) -> Path:
    path = UPLOAD_DIR / str(user_id)
    path.mkdir(parents=True, exist_ok=True)
    return path

@bot.message_handler(commands=["myfiles"])
def myfiles(message):
    folder = user_dir(message.from_user.id)
    names = sorted(p.name for p in folder.iterdir() if p.is_file())
    if not names:
        bot.reply_to(message, "No files uploaded yet.")
    else:
        bot.reply_to(message, "<b>Your stored files:</b>\n" +
                     "\n".join(f"• <code>{name}</code>" for name in names[:50]))

@bot.message_handler(content_types=["document"])
def receive_document(message):
    doc = message.document
    if not doc:
        return
    original_name = Path(doc.file_name or "upload.bin").name
    suffix = Path(original_name).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        bot.reply_to(message, "Only .py, .js, and .zip files are accepted.")
        return
    if doc.file_size and doc.file_size > MAX_UPLOAD_MB * 1024 * 1024:
        bot.reply_to(message, f"File is too large. Limit: {MAX_UPLOAD_MB} MB.")
        return

    try:
        info = bot.get_file(doc.file_id)
        content = bot.download_file(info.file_path)
        safe_name = f"{Path(original_name).stem[:60]}_{doc.file_unique_id[:12]}{suffix}"
        destination = user_dir(message.from_user.id) / safe_name
        destination.write_bytes(content)
        bot.reply_to(
            message,
            f"Stored <code>{safe_name}</code> successfully.\n"
            "Security mode: storage only; it was NOT executed."
        )
        if message.from_user.id == OWNER_ID:
            log.info("Owner uploaded %s (%d bytes)", safe_name, len(content))
    except Exception:
        log.exception("Upload failed")
        bot.reply_to(message, "Upload failed. Check the Render logs and try again.")

@bot.message_handler(func=lambda m: True)
def fallback(message):
    bot.reply_to(message, "Use /start, /help, or send a supported file.")

if __name__ == "__main__":
    Thread(target=run_web, daemon=True).start()
    log.info("Starting PRIMIUM safe file bot")
    bot.infinity_polling(skip_pending=True, timeout=30, long_polling_timeout=25)
