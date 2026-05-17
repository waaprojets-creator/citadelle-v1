"""Tests d'intégration verifier (mocks). À exécuter en local après pip install."""
from __future__ import annotations

import os

os.environ.setdefault("TELEGRAM_BOT_TOKEN", "x")
os.environ.setdefault("TELEGRAM_OWNER_CHAT_ID", "0")
os.environ.setdefault("GROQ_API_KEY", "x")
os.environ.setdefault("HF_TOKEN", "x")
os.environ.setdefault("SUPABASE_URL", "https://x.supabase.co")
os.environ.setdefault("SUPABASE_KEY", "x")
os.environ.setdefault("GITHUB_TOKEN", "x")
os.environ.setdefault("GITHUB_STATE_REPO", "x/y")
os.environ.setdefault("VERIFY_THRESHOLD", "0.75")


def test_config_loads():
    from citadelle.config import config

    assert config.verify_threshold == 0.75
    assert config.max_retries == 2


if __name__ == "__main__":
    test_config_loads()
    print("OK")
