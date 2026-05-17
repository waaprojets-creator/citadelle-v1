"""Wrappers LLM : Groq (producer + critic), HF Inference (embeddings)."""
from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

import httpx
from groq import AsyncGroq

from .config import config

log = logging.getLogger(__name__)

_groq = AsyncGroq(api_key=config.groq_api_key)
_http = httpx.AsyncClient(timeout=30.0)


async def call_groq(
    messages: list[dict[str, str]],
    model: str | None = None,
    json_mode: bool = False,
    temperature: float = 0.4,
    max_retries: int = 2,
) -> str:
    """Appel Groq avec retry exponential backoff."""
    model = model or config.groq_producer_model
    kwargs: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
    }
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}

    last_exc: Exception | None = None
    for attempt in range(max_retries + 1):
        try:
            resp = await _groq.chat.completions.create(**kwargs)
            return resp.choices[0].message.content or ""
        except Exception as e:
            last_exc = e
            wait = 2**attempt
            log.warning("Groq call failed (attempt %d): %s. Retry in %ds", attempt, e, wait)
            await asyncio.sleep(wait)
    raise RuntimeError(f"Groq failed after {max_retries + 1} attempts: {last_exc}")


async def call_groq_json(
    messages: list[dict[str, str]],
    model: str | None = None,
    temperature: float = 0.2,
) -> dict[str, Any]:
    """Appel Groq forcé JSON, parsé."""
    raw = await call_groq(messages, model=model, json_mode=True, temperature=temperature)
    try:
        return json.loads(raw)
    except json.JSONDecodeError as e:
        log.error("Invalid JSON from Groq: %s — raw: %s", e, raw[:300])
        return {"_parse_error": str(e), "_raw": raw}


async def embed(text: str) -> list[float]:
    """Embeddings 384 dim via HF Inference API (gratuit)."""
    url = f"https://api-inference.huggingface.co/pipeline/feature-extraction/{config.hf_embedding_model}"
    headers = {"Authorization": f"Bearer {config.hf_token}"}
    payload = {"inputs": text, "options": {"wait_for_model": True}}

    for attempt in range(3):
        try:
            r = await _http.post(url, headers=headers, json=payload)
            r.raise_for_status()
            data = r.json()
            if isinstance(data, list) and data and isinstance(data[0], list):
                return data[0] if isinstance(data[0][0], float) else data[0][0]
            if isinstance(data, list) and data and isinstance(data[0], float):
                return data
            log.warning("Unexpected embedding shape: %s", str(data)[:200])
            return []
        except Exception as e:
            log.warning("Embedding attempt %d failed: %s", attempt, e)
            await asyncio.sleep(2**attempt)
    return []
