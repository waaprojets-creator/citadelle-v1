"""Scheduler in-process — flush event log + reflection nocturne."""
from __future__ import annotations

import logging
from datetime import datetime, timezone

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from .eventlog import flush, log_event
from .memory import _client  # noqa: F401  (réservé pour futures jobs)

log = logging.getLogger(__name__)


async def heartbeat() -> None:
    await log_event(
        "heartbeat", {"ts": datetime.now(timezone.utc).isoformat(), "alive": True}
    )
    await flush()


async def nightly_reflection() -> None:
    """À 3h du matin : digest patterns d'échec."""
    from .memory import _client as supa

    try:
        resp = (
            supa.table("episodes")
            .select("id, task_kind, score, outcome")
            .lt("score", 0.65)
            .order("ts", desc=True)
            .limit(50)
            .execute()
        )
        episodes = resp.data or []
        await log_event(
            "nightly_reflection",
            {"n_failures": len(episodes), "samples": episodes[:10]},
        )
        await flush()
    except Exception as e:
        log.error("nightly_reflection failed: %s", e)


def build_scheduler() -> AsyncIOScheduler:
    sched = AsyncIOScheduler(timezone="UTC")
    sched.add_job(heartbeat, "interval", minutes=15, id="heartbeat")
    sched.add_job(nightly_reflection, "cron", hour=3, minute=0, id="nightly")
    return sched
