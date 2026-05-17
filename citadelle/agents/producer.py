"""Agent producteur — génère une réponse à partir d'une tâche, avec contexte d'épisodes passés."""
from __future__ import annotations

import json
from typing import Any

from ..config import config
from ..llm import call_groq

PRODUCER_SYSTEM = """Tu es Citadelle, un assistant agentique honnête, dense et direct.
Tu raisonnes à partir d'un contexte fourni (faits passés, épisodes similaires, critiques antérieures).
Règles strictes :
- Pas de fioritures, pas d'introduction creuse.
- Si tu ne sais pas, dis-le.
- Cite tes sources quand disponibles.
- Si une critique antérieure t'a signalé des défauts, corrige-les explicitement."""


def _format_episodes(episodes: list[dict[str, Any]]) -> str:
    if not episodes:
        return "(aucun épisode similaire passé)"
    lines = []
    for e in episodes[:5]:
        lines.append(
            f"- score={e.get('score'):.2f} | action={json.dumps(e.get('action'), ensure_ascii=False)[:200]}"
        )
    return "\n".join(lines)


def _format_prior_attempts(attempts: list[dict[str, Any]]) -> str:
    if not attempts:
        return ""
    out = ["\n\n[TENTATIVES PRÉCÉDENTES — CORRIGE LES DÉFAUTS SIGNALÉS]"]
    for i, a in enumerate(attempts, 1):
        crit = a.get("critique", {})
        out.append(
            f"Tentative {i} — score={crit.get('score', '?')}\n"
            f"Issues: {crit.get('issues', [])}\n"
            f"Suggestion: {crit.get('suggestion', '')}"
        )
    return "\n".join(out)


async def run(
    task: dict[str, Any],
    similar_episodes: list[dict[str, Any]] | None = None,
    prior_attempts: list[dict[str, Any]] | None = None,
) -> str:
    """Produit une réponse à la tâche."""
    similar_episodes = similar_episodes or []
    prior_attempts = prior_attempts or []

    user_msg = (
        f"TÂCHE: {task.get('query', '')}\n\n"
        f"INTENT: {task.get('intent', 'general')}\n\n"
        f"ÉPISODES SIMILAIRES PASSÉS (utilise les patterns à haut score) :\n"
        f"{_format_episodes(similar_episodes)}"
        f"{_format_prior_attempts(prior_attempts)}\n\n"
        f"Réponds maintenant."
    )

    return await call_groq(
        messages=[
            {"role": "system", "content": PRODUCER_SYSTEM},
            {"role": "user", "content": user_msg},
        ],
        model=config.groq_producer_model,
        temperature=0.5,
    )
