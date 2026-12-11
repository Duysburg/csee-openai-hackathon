---
id: T0008
title: Recall: brain service finds the repeated task and drafts messages
owner: "@unassigned"
status: next
priority: high
paths: [brain/, ai/prompts/, skills/]
---

## Goal
From `demo/fixtures/two-leads.jsonl`, `/detect` returns a correct `Pattern` (confidence >= 0.75, 8 remaining rows); `/plan` drafts 8 personalized messages; `/explain` returns summary + SOP markdown. Details: `PLAN.md` §8 T0008.

## Context
- Python FastAPI on 127.0.0.1:8787, run with `uv run brain`. Pydantic mirror of `app/src/shared/events.ts` (camelCase aliases).
- Deterministic repetition detection in code first, then `ask_json()` from `ai/llm.py` to name the task, map values to sheet columns and mark uncertain steps. Never create an OpenAI client directly.
- Wrap steps in `@observe(name="detect-pattern" | "draft-messages" | "explain-run")`, so one demo run is one Langfuse trace (pairs with T0006).
- Skills stored as `skills/<id>.json` + `skills/<id>.md`.

## Needs from others
- [ ] T0010 @handle: `demo/fixtures/two-leads.jsonl` and `demo/leads.xlsx` by Sat 08:00
- [ ] T0006 @Duysburg: confirm Langfuse keys work so the M0 call shows a trace

## For others

## Log
- 21:55 created from PLAN.md
