"""Client Supabase — facts (immuables), beliefs (mutables), episodes (apprentissage)."""
from __future__ import annotations

import logging
from typing import Any

from supabase import Client, create_client

from .config import config
from .llm import embed

log = logging.getLogger(__name__)

_client: Client = create_client(config.supabase_url, config.supabase_key)


async def record_fact(source: str, kind: str, payload: dict[str, Any]) -> int | None:
    """Append-only. Embed la version texte du payload pour recherche sémantique."""
    text_repr = payload.get("text") or str(payload)
    emb = await embed(text_repr) if text_repr else []
    row = {"source": source, "kind": kind, "payload": payload}
    if emb:
        row["embedding"] = emb
    try:
        resp = _client.table("facts").insert(row).execute()
        return resp.data[0]["id"] if resp.data else None
    except Exception as e:
        log.error("record_fact failed: %s", e)
        return None


def update_belief(key: str, value: dict[str, Any], confidence: float = 0.5) -> None:
    """Upsert d'une croyance."""
    row = {"key": key, "value": value, "confidence": confidence}
    try:
        _client.table("beliefs").upsert(row, on_conflict="key").execute()
    except Exception as e:
        log.error("update_belief failed: %s", e)


def get_belief(key: str) -> dict[str, Any] | None:
    try:
        resp = _client.table("beliefs").select("*").eq("key", key).limit(1).execute()
        return resp.data[0] if resp.data else None
    except Exception as e:
        log.error("get_belief failed: %s", e)
        return None


async def store_episode(
    task_kind: str,
    context: dict[str, Any],
    action: dict[str, Any],
    outcome: dict[str, Any],
    score: float,
    verified_by: str = "critic_llm",
) -> int | None:
    """Enregistre un épisode complet pour apprentissage futur."""
    text_repr = context.get("query") or context.get("text") or str(context)
    emb = await embed(text_repr) if text_repr else []
    row = {
        "task_kind": task_kind,
        "context": context,
        "action": action,
        "outcome": outcome,
        "score": score,
        "verified_by": verified_by,
    }
    if emb:
        row["embedding"] = emb
    try:
        resp = _client.table("episodes").insert(row).execute()
        return resp.data[0]["id"] if resp.data else None
    except Exception as e:
        log.error("store_episode failed: %s", e)
        return None


async def recall_similar_episodes(
    task_kind: str, query_text: str, k: int = 5
) -> list[dict[str, Any]]:
    """Retourne k épisodes passés sémantiquement similaires pour ce task_kind."""
    emb = await embed(query_text)
    if not emb:
        return []
    try:
        resp = _client.rpc(
            "match_episodes",
            {"query_embedding": emb, "match_task_kind": task_kind, "match_count": k},
        ).execute()
        return resp.data or []
    except Exception as e:
        log.error("recall_similar_episodes failed: %s", e)
        return []


async def recall_similar_facts(query_text: str, k: int = 5) -> list[dict[str, Any]]:
    """Recherche sémantique dans facts."""
    emb = await embed(query_text)
    if not emb:
        return []
    try:
        resp = _client.rpc(
            "match_facts", {"query_embedding": emb, "match_count": k}
        ).execute()
        return resp.data or []
    except Exception as e:
        log.error("recall_similar_facts failed: %s", e)
        return []
