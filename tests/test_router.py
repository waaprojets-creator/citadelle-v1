"""Tests du router déterministe (sans réseau)."""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_remember_command():
    # Imports déférés pour éviter le crash si env vars absentes
    import os
    os.environ.setdefault("TELEGRAM_BOT_TOKEN", "x")
    os.environ.setdefault("TELEGRAM_OWNER_CHAT_ID", "0")
    os.environ.setdefault("GROQ_API_KEY", "x")
    os.environ.setdefault("HF_TOKEN", "x")
    os.environ.setdefault("SUPABASE_URL", "https://x.supabase.co")
    os.environ.setdefault("SUPABASE_KEY", "x")
    os.environ.setdefault("GITHUB_TOKEN", "x")
    os.environ.setdefault("GITHUB_STATE_REPO", "x/y")

    from citadelle.router import classify

    res = asyncio.run(classify("/remember mon poids est 78kg"))
    assert res["intent"] == "remember"
    assert "78kg" in res["query"]


def test_recall_command():
    from citadelle.router import classify

    res = asyncio.run(classify("/recall poids"))
    assert res["intent"] == "recall"
    assert res["query"] == "poids"


def test_status_command():
    from citadelle.router import classify

    res = asyncio.run(classify("/status"))
    assert res["intent"] == "status"


if __name__ == "__main__":
    test_remember_command()
    test_recall_command()
    test_status_command()
    print("OK")
