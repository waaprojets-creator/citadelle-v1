"""Configuration centralisée — charge env vars, expose constantes."""
from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


def _required(name: str) -> str:
    val = os.getenv(name)
    if not val:
        raise RuntimeError(f"Missing required env var: {name}")
    return val


def _optional(name: str, default: str = "") -> str:
    return os.getenv(name, default)


@dataclass(frozen=True)
class Config:
    # Telegram
    telegram_bot_token: str = _required("TELEGRAM_BOT_TOKEN")
    telegram_owner_chat_id: int = int(_required("TELEGRAM_OWNER_CHAT_ID"))

    # Groq
    groq_api_key: str = _required("GROQ_API_KEY")
    groq_producer_model: str = _optional("GROQ_PRODUCER_MODEL", "llama-3.3-70b-versatile")
    groq_critic_model: str = _optional("GROQ_CRITIC_MODEL", "llama-3.1-8b-instant")

    # HF
    hf_token: str = _required("HF_TOKEN")
    hf_embedding_model: str = _optional(
        "HF_EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"
    )

    # Supabase
    supabase_url: str = _required("SUPABASE_URL")
    supabase_key: str = _required("SUPABASE_KEY")

    # GitHub
    github_token: str = _required("GITHUB_TOKEN")
    github_state_repo: str = _required("GITHUB_STATE_REPO")

    # Verifier
    verify_threshold: float = float(_optional("VERIFY_THRESHOLD", "0.75"))
    max_retries: int = int(_optional("MAX_RETRIES", "2"))


config = Config()
