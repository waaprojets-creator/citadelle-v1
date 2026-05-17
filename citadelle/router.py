"""Routing déterministe — classifie l'intent par règles, fallback LLM si ambigu."""
from __future__ import annotations

import logging
import re
from typing import Any

from .llm import call_groq_json

log = logging.getLogger(__name__)

# Intents supportés en Phase 0
INTENTS = {
    "remember",       # mémoriser un fait
    "recall",         # recherche dans la mémoire
    "research",       # question nécessitant raisonnement / recherche
    "chat",           # conversation simple
    "status",         # ping système
}

# Règles déterministes (priorité au plus spécifique)
RULES: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"^/start\b", re.I), "status"),
    (re.compile(r"^/status\b", re.I), "status"),
    (re.compile(r"^/remember\s+", re.I), "remember"),
    (re.compile(r"^/recall\s+", re.I), "recall"),
    (re.compile(r"^/recall\b", re.I), "recall"),
    (re.compile(r"^(souviens-toi|retiens|note que)\b", re.I), "remember"),
    (re.compile(r"^(recherche|cherche|trouve|qu'est-ce que|comment|pourquoi|explique)\b", re.I), "research"),
]

CLASSIFIER_SYSTEM = """Classifie le message utilisateur dans UN intent parmi :
- remember : utilisateur veut mémoriser un fait
- recall : utilisateur veut retrouver une info en mémoire
- research : question nécessitant raisonnement ou recherche
- chat : conversation simple, sociale, ambiguë
- status : ping système, santé

Retourne UNIQUEMENT du JSON : {"intent": "<nom>", "confidence": <0-1>}"""


def _strip_command(text: str, intent: str) -> str:
    """Retire le préfixe de commande pour ne garder que le contenu."""
    patterns = {
        "remember": r"^/remember\s+|^(souviens-toi|retiens|note que)\s+",
        "recall": r"^/recall\s*",
    }
    if intent in patterns:
        return re.sub(patterns[intent], "", text, count=1, flags=re.I).strip()
    return text.strip()


async def classify(text: str) -> dict[str, Any]:
    """Retourne {intent, query, confidence}."""
    text = text.strip()
    if not text:
        return {"intent": "chat", "query": "", "confidence": 1.0}

    # Règles déterministes
    for pattern, intent in RULES:
        if pattern.search(text):
            query = _strip_command(text, intent)
            return {"intent": intent, "query": query, "confidence": 1.0}

    # Fallback LLM
    try:
        verdict = await call_groq_json(
            messages=[
                {"role": "system", "content": CLASSIFIER_SYSTEM},
                {"role": "user", "content": text[:500]},
            ],
            temperature=0.0,
        )
        intent = verdict.get("intent", "chat")
        if intent not in INTENTS:
            intent = "chat"
        return {
            "intent": intent,
            "query": text,
            "confidence": float(verdict.get("confidence", 0.5)),
        }
    except Exception as e:
        log.warning("LLM classify failed: %s — fallback chat", e)
        return {"intent": "chat", "query": text, "confidence": 0.3}
