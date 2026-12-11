---
id: T0006
title: Langfuse tracing and evals for the Langfuse challenge
owner: "@Duysburg"
status: doing
priority: high
paths: [ai/llm.py, smoke.py, tests/test_llm.py, .claude/skills/langfuse/]
---

## Goal
Every LLM call shows up in Langfuse with model, tokens and cost. Then one eval score on real traces, and a 1-minute recording that shows how Langfuse helped us find a failure or cut cost (the Langfuse challenge deliverable).

## Context
- **Langfuse challenge "Best use of observability and evals"**, a side prize next to every track. Judged on (1) fit to our problem, (2) real improvement of the app or UX. Deliverable: a **1-minute recording** of how we used Langfuse to understand the agent, check cost, catch a failure in a trace, or similar.
- Angles from the Langfuse talk: make it cheaper (cost per step), check quality (score outputs), improve retrieval, catch failures at scale (LLM judge), let an agent inspect traces, test 50 real cases.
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

## Log
- 17:20 created, skill installed, tracing reworked to capture model, tokens and cost
- 17:30 audited against langfuse.com best practices with the skill (SDK 5.3.0 = latest, skill = upstream HEAD): Claude generations now get role-labeled input (system + user) instead of raw function args. Not yet checked on a live trace: no keys in `.env` yet
