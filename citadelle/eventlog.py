"""Event log immuable — buffer en mémoire, push JSONL vers GitHub repo citadelle-state."""
from __future__ import annotations

import asyncio
import base64
import json
import logging
from datetime import datetime, timezone
from typing import Any

import httpx

from .config import config

log = logging.getLogger(__name__)

_buffer: list[dict[str, Any]] = []
_lock = asyncio.Lock()
_http = httpx.AsyncClient(timeout=20.0)

FLUSH_THRESHOLD = 20  # events
FLUSH_INTERVAL_S = 60


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _today_path() -> str:
    return f"events/{datetime.now(timezone.utc).strftime('%Y-%m-%d')}.jsonl"


async def log_event(kind: str, data: dict[str, Any]) -> None:
    """Ajoute un événement au buffer. Flush auto si seuil atteint."""
    event = {"ts": _now_iso(), "kind": kind, "data": data}
    async with _lock:
        _buffer.append(event)
        should_flush = len(_buffer) >= FLUSH_THRESHOLD
    if should_flush:
        await flush()


async def flush() -> None:
    """Push le buffer accumulé vers GitHub repo citadelle-state."""
    async with _lock:
        if not _buffer:
            return
        events = _buffer.copy()
        _buffer.clear()

    path = _today_path()
    new_content = "\n".join(json.dumps(e, ensure_ascii=False) for e in events) + "\n"

    headers = {
        "Authorization": f"Bearer {config.github_token}",
        "Accept": "application/vnd.github+json",
    }
    base_url = f"https://api.github.com/repos/{config.github_state_repo}/contents/{path}"

    try:
        # Lire l'existant si présent
        r = await _http.get(base_url, headers=headers)
        existing_content = ""
        sha = None
        if r.status_code == 200:
            data = r.json()
            sha = data.get("sha")
            existing_content = base64.b64decode(data["content"]).decode("utf-8")
        elif r.status_code != 404:
            log.error("GitHub GET failed: %s — %s", r.status_code, r.text[:200])

        merged = existing_content + new_content
        payload = {
            "message": f"events: +{len(events)} @ {_now_iso()}",
            "content": base64.b64encode(merged.encode("utf-8")).decode("ascii"),
        }
        if sha:
            payload["sha"] = sha

        r2 = await _http.put(base_url, headers=headers, json=payload)
        if r2.status_code not in (200, 201):
            log.error("GitHub PUT failed: %s — %s", r2.status_code, r2.text[:200])
            # Re-buffer en cas d'échec
            async with _lock:
                _buffer.extend(events)
    except Exception as e:
        log.error("flush failed: %s", e)
        async with _lock:
            _buffer.extend(events)


async def periodic_flush() -> None:
    """Tâche background — flush toutes les FLUSH_INTERVAL_S."""
    while True:
        await asyncio.sleep(FLUSH_INTERVAL_S)
        try:
            await flush()
        except Exception as e:
            log.error("periodic_flush error: %s", e)
