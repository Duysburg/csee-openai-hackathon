"""Offline tests for ai/llm.py: no keys, no network. Run: uv run pytest -q"""

from pydantic import BaseModel

from ai import llm


class Answer(BaseModel):
    city: str


def _fake_calls(monkeypatch):
    calls = []
    monkeypatch.setattr(llm, "PROVIDER", "openai")
    monkeypatch.setenv("LLM_MODEL", "test-model")
    monkeypatch.setattr(llm, "_ask_openai", lambda p, s: calls.append(p) or "Paris")
    monkeypatch.setattr(llm, "_json_openai", lambda p, sc, s: calls.append(p) or sc(city="Paris"))
    return calls


def test_cache_off_calls_every_time(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("LLM_CACHE", raising=False)
    calls = _fake_calls(monkeypatch)
    assert llm.ask("capital of France?") == "Paris"
    assert llm.ask("capital of France?") == "Paris"
    assert len(calls) == 2


def test_cache_on_replays_text_and_json(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("LLM_CACHE", "on")
    calls = _fake_calls(monkeypatch)
    assert llm.ask("capital of France?") == "Paris"
    assert llm.ask("capital of France?") == "Paris"
    first = llm.ask_json("capital of France?", Answer)
    second = llm.ask_json("capital of France?", Answer)
    assert first == second == Answer(city="Paris")
    assert len(calls) == 2  # one live call per kind, repeats come from .llm-cache/


def test_unknown_provider_fails_clearly(monkeypatch):
    monkeypatch.setattr(llm, "PROVIDER", "gemini")
    try:
        llm.ask("hi")
    except RuntimeError as error:
        assert "gemini" in str(error)
    else:
        raise AssertionError("expected RuntimeError")


def test_generation_name_only_sent_when_tracing(monkeypatch):
    monkeypatch.setenv("LLM_MODEL", "test-model")
    monkeypatch.setattr(llm, "TRACING", False)
    assert "name" not in llm._openai_kwargs(None, "ask")  # plain OpenAI client rejects it
    monkeypatch.setattr(llm, "TRACING", True)
    assert llm._openai_kwargs("be terse", "ask") == {
        "model": "test-model",
        "instructions": "be terse",
        "name": "ask",
    }
