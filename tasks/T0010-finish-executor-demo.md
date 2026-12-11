---
id: T0010
title: Finish: executor on the mock LinkedIn page, demo data and fixtures
owner: "@unassigned"
status: next
priority: high
paths: [app/src/executor/, app/src/preload/actuator.ts, demo/]
---

## Goal
Given a `Pattern` and 8 rows, the executor messages all 8 leads on the mock page, pauses once on the ambiguous lead, and returns a `RunReport`. Details: `PLAN.md` §8 T0010.

## Context
- `demo/mock-linkedin/`: static LinkedIn-like page in our own styling (no LinkedIn logo or brand assets): search, results, profile, Message button, message dialog. Stable `data-testid`s. One lead with two same-name profiles.
- `demo/leads.xlsx`: 10 fictional leads. `demo/fixtures/two-leads.jsonl`: events of two leads done by hand (first with a hand-written fixture, later re-recorded from T0007's capture).
- Executor via `webContents.debugger` (CDP): click by selector at element centre, `Input.insertText`, wait for selector, screenshot per row. `actuator.ts` draws the highlighted cursor. `Esc` stops after the current step.

## Needs from others
- [ ] T0007 @handle: a way to get the mock LinkedIn tab's `webContents` from `app/src/executor/` and the `run:*` IPC channels

## For others

## Log
- 21:55 created from PLAN.md
