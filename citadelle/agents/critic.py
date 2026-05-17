"""Agent critique — évalue strictement un output, retourne score + issues."""
from __future__ import annotations

from typing import Any

from ..config import config
from ..llm import call_groq_json

CRITIC_SYSTEM = """Tu es un critique strict et impitoyable.
Tu évalues une réponse produite par un autre agent face à une tâche donnée.
Tu retournes UNIQUEMENT du JSON valide avec ce schéma exact :

{
  "score": <float 0.0 à 1.0>,
  "issues": [<liste de défauts précis et factuels>],
  "suggestion": "<une instruction concrète pour améliorer>",
  "verdict": "accept|retry|escalate"
}

Critères d'évaluation :
- Justesse factuelle (40%)
- Complétude vs la demande (25%)
- Densité et absence de fioritures (15%)
- Honnêteté (admet ses incertitudes) (10%)
- Actionnabilité (10%)

Sois sévère. Score >= 0.85 = excellent. Score 0.6-0.85 = acceptable mais perfectible.
Score < 0.6 = insuffisant, retry obligatoire."""


async def evaluate(task: dict[str, Any], output: str) -> dict[str, Any]:
    """Évalue un output et retourne un verdict structuré."""
    user_msg = (
        f"TÂCHE ORIGINALE :\n{task.get('query', '')}\n\n"
        f"INTENT : {task.get('intent', 'general')}\n\n"
        f"RÉPONSE À ÉVALUER :\n{output}\n\n"
        f"Évalue maintenant. JSON strict uniquement."
    )

    verdict = await call_groq_json(
        messages=[
            {"role": "system", "content": CRITIC_SYSTEM},
            {"role": "user", "content": user_msg},
        ],
        model=config.groq_critic_model,
        temperature=0.1,
    )

    # Validation défensive — si le critique échoue, on retourne un score neutre
    if "_parse_error" in verdict:
        return {
            "score": 0.5,
            "issues": ["critic_parse_error"],
            "suggestion": "Retry avec critique manuelle",
            "verdict": "retry",
            "raw": verdict.get("_raw", "")[:300],
        }

    # Bornes
    score = float(verdict.get("score", 0.5))
    verdict["score"] = max(0.0, min(1.0, score))
    return verdict
