---
id: T0009
title: Ask: pet window with DM-style suggestion, choices and run log
owner: "@unassigned"
status: next
priority: high
paths: [app/src/pet/]
---

## Goal
The scripted sequence suggest → approve first message → progress → pause on ambiguous lead → done → save skill looks good enough for the stage. Details: `PLAN.md` §8 T0009.

## Context
- React in the frameless pet window. Idle pet, recording dot, bubble with choices (`run_all`, `run_one`, `edit_message`, `not_now`, `never`), inline message editor, progress list, explanation card with seconds saved, skills drawer.
- Talks only through the IPC channels in `PLAN.md` §5. Build first against a fake IPC that replays a scripted sequence, so this task does not wait for capture or the brain.

## Needs from others
- [ ] T0007 @handle: pet window created and the IPC channel names exposed in preload by M0

## For others

## Log
- 21:55 created from PLAN.md
