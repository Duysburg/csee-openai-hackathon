---
id: T0006
title: Langfuse tracing and evals for the Langfuse challenge
owner: "@Duysburg"
status: doing
priority: high
paths: [ai/llm.py, smoke.py, tests/test_llm.py, .claude/skills/langfuse/, .env.example, .gitignore]
---

## Goal
Every LLM call shows up in Langfuse with model, tokens and cost. Then one eval score on real traces, and a 1-minute recording that shows how Langfuse helped us find a failure or cut cost (the Langfuse challenge deliverable).

## Context
- **Langfuse challenge "Best use of observability and evals"**, a side prize next to every track. Judged on (1) fit to our problem, (2) real improvement of the app or UX. Deliverable: a **1-minute recording** of how we used Langfuse to understand the agent, check cost, catch a failure in a trace, or similar.
- Angles from the Langfuse talk: make it cheaper (cost per step), check quality (score outputs), improve retrieval, catch failures at scale (LLM judge), let an agent inspect traces, test 50 real cases.
- **Judge's current focus (Annabell, 2026-12-11):** agent failures and wrong behavior: lying, sass, broken tool loops, wrong tool use. She pointed at Langfuse's pre-built evaluator templates for agent execution quality (Evaluators → New evaluator → template). Our angle: evals + observability, security where possible (secrets/PII in prompts and tool outputs, prompt injection, tool loops, false success claims).
- Contact: Annabell Schäfer (Applied AI, Langfuse), on site Fri afternoon and Sat ~10:00-12:00, LinkedIn for urgent questions.
- Skill installed in `.claude/skills/langfuse/` (from github.com/langfuse/skills, commit efefd93). Your agent loads it for any Langfuse work.
- Keys: free account at https://cloud.langfuse.com (EU), project → Settings → API Keys, into `.env` (`LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `LANGFUSE_BASE_URL=https://cloud.langfuse.com`). Never paste keys into a chat.

## Needs from others

## For others
- **Tracing is automatic** once `LANGFUSE_SECRET_KEY` is in your `.env`: every `ask()` / `ask_json()` call is a `generation` with model, tokens, cost and latency (OpenAI via Langfuse's drop-in wrapper). Answers served from `LLM_CACHE` make no call and no trace.
- **Name your pipeline steps** so one run is one trace with one child per step (judges and dashboards target these names, keep them stable, verb first):
  ```python
  from ai.llm import ask_json, observe


  @observe(name="extract-facts")
  def extract_facts(transcript: str) -> Facts:
      return ask_json(transcript, Facts)


  @observe(name="fill-checklist")  # root: one trace per site visit
  def fill_checklist(photos, transcript): ...
  ```
- Short scripts must flush before exit: `from langfuse import get_client; get_client().flush()` (see `smoke.py`).
- **Two Langfuse projects** in our org: `app` (keys in `.env`, see `.env.example`) and `coding-agents` (keys only in your agent's own config, below). Agent transcripts must not mix into the app's dashboards, evaluators and cost.
- **Trace your coding agent (optional, per person).** Both plugins read the session transcript after each turn, fail open and never block the agent. They capture prompts, tool inputs and **full tool outputs**: if your agent reads a secret, it lands in Langfuse. Do not let agents read `.env`.
  - **Claude Code** (needs `uv` on PATH). `--scope local` enables it for you in this repo only, so your other projects stay untraced:
    ```bash
    claude plugin marketplace add langfuse/Claude-Observability-Plugin
    claude plugin install langfuse-observability@langfuse-observability --scope local
    ```
    Then in a Claude Code session: `/plugin configure langfuse-observability@langfuse-observability` and enter the `coding-agents` keys (secret goes to the OS keychain) and `https://cloud.langfuse.com`. Restart Claude Code. Log: `~/.claude/state/langfuse_hook.log`.
  - **Codex** (needs Node 22+, Codex 0.143+): `codex plugin marketplace add langfuse/codex-observability-plugin`, then `codex plugin add tracing@codex-observability-plugin`. In `.codex/config.toml` of this repo:
    ```toml
    [features]
    hooks = true

    [plugins."tracing@codex-observability-plugin"]
    enabled = true
    ```
    Keys in `.codex/langfuse.json` (gitignored), then restart Codex, approve the Langfuse Stop hook, send two messages, search traces for `Codex Turn`:
    ```json
    {"enabled": true, "public_key": "pk-lf-...", "secret_key": "sk-lf-...", "base_url": "https://cloud.langfuse.com"}
    ```
  - Sources: langfuse.com/integrations/developer-tools/claude-code and .../codex (read 2026-12-11).

## Log
- 17:20 created, skill installed, tracing reworked to capture model, tokens and cost
- 17:30 audited against langfuse.com best practices with the skill (SDK 5.3.0 = latest, skill = upstream HEAD): Claude generations now get role-labeled input (system + user) instead of raw function args. Not yet checked on a live trace: no keys in `.env` yet
- 18:20 judge focus + security angle recorded; `.env.example` split into app tracing vs coding-agent tracing (own Langfuse project, agent-native config, key files gitignored); took ownership of `.env.example` and `.gitignore` (nobody owned them)
- 22:10 learnings from the Langfuse talk, Annabell's example trace and Discord steps in `docs/langfuse-learnings.md`; online evals + 1-min video split into T0011
