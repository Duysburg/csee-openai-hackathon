# Agent instructions (Claude Code, Cursor, Codex, any agent)

Read this first. Then read `PROGRESS.md` (team state) and the task file you work on in `tasks/`.

## The project
- **Challenge:** _(fill in at kickoff: partner + problem statement, link)_
- **Our pitch in one sentence:** _(fill in)_
- **Stack:** _(fill in: language, framework, model, hosting)_
- **Demo deadline:** _(fill in, hard)_. Everything serves a working demo.
- **LLM calls:** always through `ai/llm.py` → `ask()` / `ask_json()`. Do not create SDK clients elsewhere, so provider switch, demo cache and Langfuse tracing stay in one place.

## Ownership (why we have no merge conflicts)
- **One task = one file = one owner.** `tasks/T####-slug.md`. The owner is one human, and the owner's agents act for them.
- **Write only what you own:** your task files and the code under their `paths`. Read everything.
- **Shared code** (`ai/`, config, anything outside every `paths`) changes only through a task that owns it.
- `PROGRESS.md` is append-only (log lines, decisions). Git merges parallel appends by itself (`.gitattributes`).

## Task protocol (every agent follows it)
1. **Start:** `git pull --rebase`, then `uv run board.py` (open needs for your human first). Read `AGENTS.md`, `PROGRESS.md`, your task file, and "For others" of every task you depend on.
2. **Claim:** set `status: doing` in your task file, commit `T####: start`, push. Never work on a task with another owner.
3. **Work** only inside your `paths`. Need something from another task? Add a line to *your* file under "Needs from others" (`- [ ] T#### @handle: what`), push, tell the human. Do not edit their file or their code.
4. **Hand off:** keep "For others" current: what you built, how to call it, data shapes, gotchas. That section is how agents pass context to each other.
5. **Finish:** set `status: done` (or `blocked` + reason), add a Log line, commit `T####: <what>`, push. Report to your human: what changed, how to run it, what is not done.
6. **Sync often** (`/sync` in Claude Code, or `uv run board.py @your-handle`): answer open needs that mention you in *your* "For others".

## Rules for agents
- Stay inside the task. Do not refactor unrelated code.
- Prefer the simplest thing that makes the demo work. No speculative abstractions.
- Secrets only in `.env` (see `.env.example`). Never read, print or commit `.env`.
- Blocked > 20 min: set `status: blocked` with the reason and tell your human. No silent rabbit holes.
- Decisions (stack, scope cuts, API choices) go to `PROGRESS.md` → Decisions, one line with the why.
