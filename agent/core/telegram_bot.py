"""Telegram bot interface.

Commands:
  /mail          — fetch and summarise unread inbox
  /cv <jd text>  — analyse JD and build a tailored CV
  /search <query>— search Google Drive
  /templates     — list available CV templates
  /outputs       — list generated CVs
  /help          — show available commands

Security: only the chat ID in TELEGRAM_CHAT_ID config can use the bot.
"""

import asyncio
from pathlib import Path

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from agent.config.config_reader import ConfigReader
from agent.tasks.cv_builder import CVBuilderTask
from agent.tasks.drive_search import DriveSearchTask
from agent.tasks.mail_summary import MailSummaryTask
from agent.tools.file_tool import FileTool
from agent.utils.logger import get_logger

logger = get_logger(__name__)

ALLOWED_CHAT_ID = int(ConfigReader.get("telegram_chat_id"))


def _is_authorised(update: Update) -> bool:
    return update.effective_chat.id == ALLOWED_CHAT_ID


async def _deny(update: Update) -> None:
    await update.message.reply_text("⛔ Unauthorised.")
    logger.warning(
        "Unauthorised access attempt from chat_id=%s",
        update.effective_chat.id,
    )


# ── command handlers ───────────────────────────────────────────────────────────

async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_authorised(update):
        await _deny(update)
        return

    text = (
        "🤖 *Personal Agent*\n\n"
        "/mail — summarise unread inbox\n"
        "/cv `<job description>` — analyse JD and build a tailored CV\n"
        "/jd `<job description>` — analyse JD only (no CV)\n"
        "/search `<query>` — search Google Drive\n"
        "/templates — list CV templates\n"
        "/outputs — list generated CVs\n"
        "/help — this message"
    )
    await update.message.reply_text(text, parse_mode="Markdown")


async def cmd_mail(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_authorised(update):
        await _deny(update)
        return

    await update.message.reply_text("📬 Fetching your inbox…")
    try:
        summary = await asyncio.get_event_loop().run_in_executor(
            None, lambda: MailSummaryTask().run()
        )
        # Telegram messages have a 4096-char limit
        for chunk in _split_message(summary):
            await update.message.reply_text(chunk)
    except Exception:
        logger.exception("Mail summary failed")
        await update.message.reply_text("❌ Something went wrong. Check the logs for details.")


async def cmd_cv(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_authorised(update):
        await _deny(update)
        return

    jd = " ".join(context.args) if context.args else ""
    if not jd:
        await update.message.reply_text(
            "Usage: /cv `<job description text>`\n\n"
            "Tip: paste the full JD — more detail = better CV.",
            parse_mode="Markdown",
        )
        return

    await update.message.reply_text("⚙️ Analysing JD and building CV…")
    try:
        task = CVBuilderTask()
        jd_analysis, output_path = await asyncio.get_event_loop().run_in_executor(
            None, lambda: task.run(jd)
        )
        reply = (
            f"✅ *CV generated:* `{output_path.name}`\n\n"
            f"*Role:* {jd_analysis.role_summary}\n\n"
            f"*Must-have skills matched:*\n"
            + "\n".join(f"  • {s}" for s in jd_analysis.must_have[:6])
            + f"\n\n*Key words:* {', '.join(jd_analysis.keywords[:10])}"
        )
        await update.message.reply_text(reply, parse_mode="Markdown")

        # Send the generated CV as a file
        with open(output_path, "rb") as f:
            await update.message.reply_document(
                document=f,
                filename=output_path.name,
                caption="Your tailored CV",
            )
    except Exception:
        logger.exception("CV build failed")
        await update.message.reply_text("❌ Something went wrong. Check the logs for details.")


async def cmd_jd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_authorised(update):
        await _deny(update)
        return

    jd = " ".join(context.args) if context.args else ""
    if not jd:
        await update.message.reply_text("Usage: /jd `<job description text>`", parse_mode="Markdown")
        return

    await update.message.reply_text("🔍 Analysing job description…")
    try:
        task = CVBuilderTask()
        analysis = await asyncio.get_event_loop().run_in_executor(
            None, lambda: task.analyse_jd_only(jd)
        )
        reply = (
            f"*Role summary:*\n{analysis.role_summary}\n\n"
            f"*Must-have skills:*\n"
            + "\n".join(f"  • {s}" for s in analysis.must_have)
            + f"\n\n*Nice-to-have:*\n"
            + "\n".join(f"  • {s}" for s in analysis.nice_to_have)
            + f"\n\n*Key words:* {', '.join(analysis.keywords)}\n\n"
            f"*Tone:* {analysis.tone}"
        )
        if analysis.red_flags:
            reply += "\n\n⚠️ *Red flags:*\n" + "\n".join(f"  • {r}" for r in analysis.red_flags)

        for chunk in _split_message(reply):
            await update.message.reply_text(chunk, parse_mode="Markdown")
    except Exception:
        logger.exception("JD analysis failed")
        await update.message.reply_text("❌ Something went wrong. Check the logs for details.")


async def cmd_search(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_authorised(update):
        await _deny(update)
        return

    query = " ".join(context.args) if context.args else ""
    if not query:
        await update.message.reply_text("Usage: /search `<what to find>`", parse_mode="Markdown")
        return

    await update.message.reply_text(f"🔎 Searching Drive for: {query}")
    try:
        results = await asyncio.get_event_loop().run_in_executor(
            None, lambda: DriveSearchTask().run(query)
        )
        if not results:
            await update.message.reply_text("No files found.")
            return

        lines = [f"*Found {len(results)} file(s):*\n"]
        for f in results:
            lines.append(f"  📄 `{f.name}`\n      _{f.mime_type.split('.')[-1]}_ · {f.modified_time[:10]}")
        await update.message.reply_text("\n".join(lines), parse_mode="Markdown")
    except Exception:
        logger.exception("Drive search failed")
        await update.message.reply_text("❌ Something went wrong. Check the logs for details.")


async def cmd_templates(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_authorised(update):
        await _deny(update)
        return

    templates = FileTool().list_templates()
    if not templates:
        await update.message.reply_text("No templates found in templates/")
        return
    await update.message.reply_text(
        "*Available CV templates:*\n" + "\n".join(f"  • `{t}`" for t in templates),
        parse_mode="Markdown",
    )


async def cmd_outputs(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_authorised(update):
        await _deny(update)
        return

    outputs = FileTool().list_outputs()
    if not outputs:
        await update.message.reply_text("No generated files yet.")
        return
    await update.message.reply_text(
        "*Generated CVs:*\n" + "\n".join(f"  • `{o}`" for o in outputs[-10:]),
        parse_mode="Markdown",
    )


async def unknown_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_authorised(update):
        await _deny(update)
        return
    await update.message.reply_text("Unknown command. Use /help to see what I can do.")


# ── utils ──────────────────────────────────────────────────────────────────────

def _split_message(text: str, limit: int = 4000) -> list[str]:
    if len(text) <= limit:
        return [text]
    chunks = []
    while text:
        chunks.append(text[:limit])
        text = text[limit:]
    return chunks


# ── bot runner ─────────────────────────────────────────────────────────────────

def run_bot() -> None:
    token = ConfigReader.get("telegram_bot_token")
    app = Application.builder().token(token).build()

    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("start", cmd_help))
    app.add_handler(CommandHandler("mail", cmd_mail))
    app.add_handler(CommandHandler("cv", cmd_cv))
    app.add_handler(CommandHandler("jd", cmd_jd))
    app.add_handler(CommandHandler("search", cmd_search))
    app.add_handler(CommandHandler("templates", cmd_templates))
    app.add_handler(CommandHandler("outputs", cmd_outputs))
    app.add_handler(MessageHandler(filters.COMMAND, unknown_command))

    logger.info("Telegram bot started (allowed chat_id=%d)", ALLOWED_CHAT_ID)
    app.run_polling()
