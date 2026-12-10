"""Smoke test: one call through ai.llm. Run: uv run smoke.py"""

import os

from ai.llm import PROVIDER, ask

print(f"[{PROVIDER}]", ask("Reply with exactly: ok"))

if os.getenv("LANGFUSE_SECRET_KEY"):
    from langfuse import get_client

    get_client().flush()  # short script: send the trace before exit
