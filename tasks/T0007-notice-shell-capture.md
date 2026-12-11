---
id: T0007
title: Notice: Electron shell, watch toggle and DOM capture
owner: "@unassigned"
status: next
priority: high
paths: [app/package.json, app/forge.config.ts, app/src/main/, app/src/preload/capture.ts, app/src/shared/]
---

## Goal
With watch on, doing one lead by hand writes ~10 clean, redacted `CaptureEvent`s to `events.jsonl` and sends them to the brain. Details: `PLAN.md` §8 T0007.

## Context
- Electron Forge (Vite + TypeScript). Workspace window with two tabs (leads sheet, mock LinkedIn from `demo/`), frameless always-on-top pet window, tray with watch toggle.
- Owns the shared schema `app/src/shared/events.ts` (`PLAN.md` §5) and the IPC channels. Others change them only through a need to this task.
- Applies the "when to stay quiet" rules (`PLAN.md` §6) before sending `pet:suggest`.
- M0 (Fri 23:30): both windows open, one click reaches the brain, a dummy bubble shows.

## Needs from others
- [ ] T0008 @handle: brain running on 127.0.0.1:8787 with `/events` and `/detect` stubs by M0
- [ ] T0010 @handle: `demo/mock-linkedin/index.html` and `demo/leads.xlsx` (stubs are fine for M0)

## For others

## Log
- 21:55 created from PLAN.md
