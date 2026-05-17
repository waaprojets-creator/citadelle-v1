"""Bot Telegram — handlers et dispatch vers Citadelle."""
from __future__ import annotations

import logging
from datetime import datetime, timezone

from telegram import Update
from telegram.constants import ChatAction, ParseMode
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from .config import config
from .eventlog import log_event
from .memory import recall_similar_facts, record_fact
from .router import classify
from .verifier import run_with_verification

log = logging.getLogger(__name__)

_START_TIME = datetime.now(timezone.utc)


def _is_owner(update: Update) -> bool:
    if not update.effective_chat:
        return False
    return update.effective_chat.id == config.telegram_owner_chat_id


async def _reject_unknown(update: Update) -> None:
    if update.message:
        await update.message.reply_text("Accès refusé.")


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_owner(update):
        return await _reject_unknown(update)
    await log_event("user_command", {"cmd": "start"})
    await update.message.reply_text(
        "Citadelle en ligne.\n"
        "Commandes : /status /remember /recall\n"
        "Ou parle-moi librement."
    )


async def cmd_status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_owner(update):
        return await _reject_unknown(update)
    uptime = datetime.now(timezone.utc) - _START_TIME
    h = int(uptime.total_seconds() // 3600)
    m = int((uptime.total_seconds() % 3600) // 60)
    await update.message.reply_text(
        f"Uptime : {h}h{m:02d}\n"
        f"Seuil verification : {config.verify_threshold}\n"
        f"Producer : {config.groq_producer_model}\n"
        f"Critic : {config.groq_critic_model}"
    )
    await log_event("user_command", {"cmd": "status", "uptime_s": int(uptime.total_seconds())})


async def cmd_remember(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_owner(update):
        return await _reject_unknown(update)
    text = update.message.text or ""
    payload = {"text": text.replace("/remember", "", 1).strip()}
    if not payload["text"]:
        await update.message.reply_text("Usage : /remember <ton fait>")
        return
    fact_id = await record_fact("user", "memory", payload)
    await log_event("user_command", {"cmd": "remember", "fact_id": fact_id})
    await update.message.reply_text(f"Mémorisé (#{fact_id}).")


async def cmd_recall(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_owner(update):
        return await _reject_unknown(update)
    query = (update.message.text or "").replace("/recall", "", 1).strip()
    if not query:
        await update.message.reply_text("Usage : /recall <requête>")
        return
    results = await recall_similar_facts(query, k=5)
    await log_event("user_command", {"cmd": "recall", "n_results": len(results)})
    if not results:
        await update.message.reply_text("Aucun souvenir similaire.")
        return
    lines = []
    for r in results:
        sim = r.get("similarity", 0)
        text = r.get("payload", {}).get("text", "")[:200]
        lines.append(f"• ({sim:.2f}) {text}")
    await update.message.reply_text("\n".join(lines))


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not _is_owner(update):
        return await _reject_unknown(update)
    text = (update.message.text or "").strip()
    if not text:
        return

    await update.message.chat.send_action(ChatAction.TYPING)
    await log_event("user_message", {"text": text[:500]})

    # Classification
    routed = await classify(text)
    intent = routed["intent"]

    # Dispatch
    if intent == "remember":
        await record_fact("user", "memory", {"text": routed["query"]})
        await update.message.reply_text("Mémorisé.")
        return

    if intent == "recall":
        results = await recall_similar_facts(routed["query"], k=5)
        if not results:
            await update.message.reply_text("Aucun souvenir similaire.")
            return
        lines = [f"• ({r.get('similarity', 0):.2f}) {r.get('payload', {}).get('text', '')[:200]}" for r in results]
        await update.message.reply_text("\n".join(lines))
        return

    if intent == "status":
        await cmd_status(update, context)
        return

    # research / chat → boucle vérifiée
    result = await run_with_verification({"query": routed["query"], "intent": intent})

    reply = result["output"]
    if result["verdict"] == "escalate":
        header = (
            f"_Confiance faible ({result['score']:.2f} après {result['attempts']} tentatives). "
            f"Voici ma meilleure tentative — souhaites-tu une escalade Claude ?_\n\n"
        )
        reply = header + reply

    # Telegram limit 4096 chars
    chunks = [reply[i : i + 4000] for i in range(0, len(reply), 4000)] or [""]
    for chunk in chunks:
        try:
            await update.message.reply_text(chunk, parse_mode=ParseMode.MARKDOWN)
        except Exception:
            await update.message.reply_text(chunk)


def build_app() -> Application:
    app = Application.builder().token(config.telegram_bot_token).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("status", cmd_status))
    app.add_handler(CommandHandler("remember", cmd_remember))
    app.add_handler(CommandHandler("recall", cmd_recall))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    return app
