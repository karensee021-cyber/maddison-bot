
import os
import sqlite3
import secrets
from telegram import Update
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    ContextTypes, filters
)

TOKEN = os.getenv("BOT_TOKEN")
DB = "maddison.db"

def setup():
    with sqlite3.connect(DB) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS users (
            chat_id INTEGER PRIMARY KEY,
            code TEXT UNIQUE
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS blocks (
            sender INTEGER,
            target INTEGER,
            UNIQUE(sender, target)
        )""")

def get_code(uid):
    with sqlite3.connect(DB) as db:
        row = db.execute(
            "SELECT code FROM users WHERE chat_id=?", (uid,)
        ).fetchone()
        if row:
            return row[0]
        code = secrets.token_hex(4)
        db.execute(
            "INSERT INTO users VALUES (?, ?)", (uid, code)
        )
        return code

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    code = get_code(update.effective_chat.id)
    await update.message.reply_text(
        "Welcome to MADDISON 💌\n\n"
        "Your anonymous code:\n"
        f"`{code}`\n\n"
        "Send a message with:\n"
        "/send CODE your message\n\n"
        "/help - Commands"
    , parse_mode="Markdown")

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "/mycode - Your code\n"
        "/send CODE message - Send anonymously\n"
        "/block CODE - Block a sender\n"
        "/report - Report the last message\n"
    )

async def mycode(update: Update, context: ContextTypes.DEFAULT_TYPE):
    code = get_code(update.effective_chat.id)
    await update.message.reply_text(f"Your code: {code}")

async def send_anon(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if len(context.args) < 2:
        await update.message.reply_text(
            "Usage: /send CODE your message"
        )
        return

    code = context.args[0]
    message = " ".join(context.args[1:])

    if len(message) > 1000:
        await update.message.reply_text("Message too long.")
        return

    sender = update.effective_chat.id

    with sqlite3.connect(DB) as db:
        row = db.execute(
            "SELECT chat_id FROM users WHERE code=?", (code,)
        ).fetchone()

        if not row:
            await update.message.reply_text("Invalid code.")
            return

        target = row[0]

        if sender == target:
            await update.message.reply_text("You cannot message yourself.")
            return

        blocked = db.execute(
            "SELECT 1 FROM blocks WHERE sender=? AND target=?",
            (target, sender)
        ).fetchone()

    if blocked:
        await update.message.reply_text("You cannot send this user a message.")
        return

    try:
        await context.bot.send_message(
            target,
            "💌 New anonymous message:\n\n" + message
        )
        context.user_data["last_target"] = target
        await update.message.reply_text("Message delivered anonymously 💌")
    except Exception:
        await update.message.reply_text("Could not deliver the message.")

async def block_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Use /block CODE")
        return

    with sqlite3.connect(DB) as db:
        row = db.execute(
            "SELECT chat_id FROM users WHERE code=?",
            (context.args[0],)
        ).fetchone()

        if not row:
            await update.message.reply_text("Invalid code.")
            return

        db.execute(
            "INSERT OR IGNORE INTO blocks VALUES (?, ?)",
            (update.effective_chat.id, row[0])
        )

    await update.message.reply_text("User blocked.")

async def report(update: Update, context: ContextTypes.DEFAULT_TYPE):
    target = context.user_data.get("last_target")
    if not target:
        await update.message.reply_text("No recent message to report.")
        return

    await update.message.reply_text(
        "Report received. Please contact the bot owner for review."
    )

async def main():
    if not TOKEN:
        raise RuntimeError("BOT_TOKEN is missing")

    setup()
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("mycode", mycode))
    app.add_handler(CommandHandler("send", send_anon))
    app.add_handler(CommandHandler("block", block_user))
    app.add_handler(CommandHandler("report", report))

    print("MADDISON is running!")
    await app.initialize()
    await app.start()
    await app.updater.start_polling()
    import asyncio
    await asyncio.Event().wait()

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())

