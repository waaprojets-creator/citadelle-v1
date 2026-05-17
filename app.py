"""Entrypoint Citadelle Phase 0 — démarre bot Telegram + scheduler + HTTP healthcheck."""
from __future__ import annotations

import asyncio
import logging
import os

from aiohttp import web

from citadelle.bot import build_app
from citadelle.eventlog import flush, log_event, periodic_flush
from citadelle.scheduler import build_scheduler

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
)
log = logging.getLogger("citadelle")


async def _health(_request: web.Request) -> web.Response:
    return web.json_response({"status": "ok", "service": "citadelle"})


async def _start_http() -> None:
    """HF Spaces attend un serveur HTTP sur le port 7860."""
    port = int(os.getenv("PORT", "7860"))
    app = web.Application()
    app.router.add_get("/", _health)
    app.router.add_get("/health", _health)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    log.info("Healthcheck HTTP listening on :%d", port)


async def main() -> None:
    log.info("Citadelle starting…")
    await log_event("system", {"event": "startup"})

    # Bot Telegram
    tg_app = build_app()
    await tg_app.initialize()
    await tg_app.start()
    await tg_app.updater.start_polling(drop_pending_updates=True)

    # Scheduler
    sched = build_scheduler()
    sched.start()

    # Healthcheck HTTP (HF Spaces)
    await _start_http()

    # Tâche background : flush événements
    asyncio.create_task(periodic_flush())

    log.info("Citadelle up & running.")
    try:
        # Tourne indéfiniment
        while True:
            await asyncio.sleep(3600)
    finally:
        log.info("Citadelle shutting down…")
        await log_event("system", {"event": "shutdown"})
        await flush()
        await tg_app.updater.stop()
        await tg_app.stop()
        await tg_app.shutdown()
        sched.shutdown()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        log.info("Interrupted")
