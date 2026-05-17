"""Cœur autocorrectif — boucle Reflexion + Chain-of-Verification."""
from __future__ import annotations

import logging
from typing import Any

from .agents import critic, producer
from .config import config
from .eventlog import log_event
from .memory import recall_similar_episodes, store_episode

log = logging.getLogger(__name__)


async def run_with_verification(task: dict[str, Any]) -> dict[str, Any]:
    """Exécute la boucle producteur → critique → retry.

    Retourne :
        {
            "output": str,
            "score": float,
            "attempts": int,
            "verdict": "accept" | "escalate",
            "history": [...]
        }
    """
    task_kind = task.get("intent", "general")
    query_text = task.get("query", "")

    # 1. Recall épisodes similaires pour informer le producer
    similar = await recall_similar_episodes(task_kind, query_text, k=5)
    if similar:
        await log_event("recall", {"task_kind": task_kind, "n_episodes": len(similar)})

    attempts: list[dict[str, Any]] = []
    final_output = ""
    final_critique: dict[str, Any] = {}

    for attempt_idx in range(config.max_retries + 1):
        # Producer
        output = await producer.run(task, similar_episodes=similar, prior_attempts=attempts)
        # Critic
        critique = await critic.evaluate(task, output)

        attempts.append({"output": output, "critique": critique})
        await log_event(
            "verification",
            {
                "attempt": attempt_idx,
                "score": critique.get("score"),
                "issues": critique.get("issues"),
                "verdict": critique.get("verdict"),
            },
        )

        final_output = output
        final_critique = critique

        if critique.get("score", 0.0) >= config.verify_threshold:
            # Succès
            await store_episode(
                task_kind=task_kind,
                context={"query": query_text, "intent": task_kind},
                action={"output": output, "attempts": attempt_idx + 1},
                outcome={"verdict": "accept", "issues": critique.get("issues", [])},
                score=critique["score"],
            )
            return {
                "output": output,
                "score": critique["score"],
                "attempts": attempt_idx + 1,
                "verdict": "accept",
                "history": attempts,
            }

    # Échec définitif → escalade
    await store_episode(
        task_kind=task_kind,
        context={"query": query_text, "intent": task_kind},
        action={"output": final_output, "attempts": len(attempts)},
        outcome={
            "verdict": "escalate",
            "issues": final_critique.get("issues", []),
            "final_score": final_critique.get("score"),
        },
        score=final_critique.get("score", 0.0),
    )
    await log_event(
        "escalation",
        {
            "task_kind": task_kind,
            "query": query_text[:200],
            "final_score": final_critique.get("score"),
            "attempts": len(attempts),
        },
    )
    return {
        "output": final_output,
        "score": final_critique.get("score", 0.0),
        "attempts": len(attempts),
        "verdict": "escalate",
        "history": attempts,
    }
