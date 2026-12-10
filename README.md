# AI hackathon starter

A starting point for a short team hackathon:
- **Coordination as Markdown:** one file per task with exactly one owner, plus a shared state file. Humans and coding agents read the same files and pass context through them, without merge conflicts.
- **One LLM entry point:** `ask()` for text, `ask_json()` for structured output. It works with OpenAI or Claude, is traced in Langfuse, and has a demo cache for offline replay.
- **Secret protection:** keys stay out of the repo.

It does not contain product code. The team chooses the product at kickoff. New here? Read `BRIEFING.md`.

| File | Purpose |
|---|---|
| `BRIEFING.md` | Team briefing: schedule, how we work, prep before the event, partners. |
| `AGENTS.md` | Project context, ownership rules and the task protocol. Claude Code (via `CLAUDE.md`), Cursor and Codex read it. |
| `tasks/` | One file per task: owner, status, priority, owned `paths`, needs, handoff. Copy `tasks/_TEMPLATE.md`. |
| `board.py` | Kanban from the task files, plus open requests to you. Prints itself after every `git pull` once hooks are installed. |
| `PROGRESS.md` | Team state: status, timeline, decisions, log, demo checklist. Append-only. |
| `DEMO.md` | Pitch structure, live script, backup plan, jury questions. |
| `ai/llm.py` | `ask(prompt, system=None) -> str` and `ask_json(prompt, Schema) -> Schema`. |
| `.claude/commands/` | Claude Code commands: `/task T###` (work on a task by the protocol) and `/sync @you`. |
| `notify.py` | Posts task changes (status, new needs) to the team chat after every push. Run by `.github/workflows/notify.yml`. |
| `smoke.py` | One live call through `ask()` to check keys, provider and tracing. |
| `tests/` | Offline tests (no keys, no network). |
| `.env.example` | Names of all keys and switches. Copy it to `.env`. Never commit `.env`. |

## Setup (5 min, needs [uv](https://docs.astral.sh/uv/))
```bash
uv sync
uv run pytest -q                  # offline, no keys needed
cp .env.example .env              # fill in keys + LLM_MODEL
uv run smoke.py                   # expect: [openai] ok
git config hackathon.handle @you  # your GitHub handle, used by board.py
uvx pre-commit install            # gitleaks + ruff before each commit, task board after each pull
```

## The LLM layer
```python
from pydantic import BaseModel

from ai.llm import ask, ask_json


class Offer(BaseModel):
    supplier: str
    price_eur: float


answer = ask("Summarize this ticket: ...", system="You are a terse support engineer.")
offer = ask_json("Extract the offer: ACME sells 100 bolts for 42 EUR.", Offer)
```

| Switch (`.env`) | Effect |
|---|---|
| `LLM_PROVIDER` | `openai` (Responses API) or `anthropic` (official SDK, default model `claude-opus-5-5`, server-side refusal fallback on) |
| `LLM_MODEL` | Model id. Required for OpenAI. |
| `LLM_CACHE=on` | Stores every answer in `.llm-cache/` and serves repeats from disk. Rehearse once, then the stage demo runs offline with identical answers. |
| `LANGFUSE_*` | Traces every `ask()` / `ask_json()` call. Empty = tracing off. |

## Secrets
- Keep keys only in `.env`. Use one key per person, each with a spending limit set by its provider.
- The gitleaks pre-commit hook catches a key before the commit. **Required for every teammate:** this repo is private on a personal account, so GitHub push protection is not available here.

## Team chat notifications
A push notifies nobody on GitHub. `.github/workflows/notify.yml` runs `notify.py` after every push to `main` that touches `tasks/` and posts status changes and new "Needs from others" lines to the team chat. Without a secret it only prints to the Actions log. Set one target (~5 min, once, by the repo owner):
- **Discord:** channel settings → Integrations → Webhooks → New Webhook → Copy URL, then `gh secret set DISCORD_WEBHOOK_URL`.
- **Telegram:** create a bot with @BotFather (`/newbot`, copy the token), add it to the team group, send one message there, read the chat id from `https://api.telegram.org/bot<token>/getUpdates`, then `gh secret set TELEGRAM_BOT_TOKEN` and `gh secret set TELEGRAM_CHAT_ID`.
- **WhatsApp:** not supported (needs the WhatsApp Business API).

The webhook URL and the bot token are secrets: only as repo secrets, never in a file. Messages name GitHub handles; they do not ping chat accounts.

## CI
GitHub Actions runs ruff and the offline tests on every push. It is information, not a gate: there is no branch protection, so a red run never blocks a merge.

## Use it
1. Create a new repo from this template with "Use this template". Keep it private during the event.
2. At kickoff, fill the blanks in `AGENTS.md` → The project, then do T001 and T002 in `tasks/`.
3. Give each agent its task: in Claude Code `/task T007`, elsewhere "Read AGENTS.md, then work on tasks/T007-*.md by the task protocol."

_Before submission, replace this README with the project README._
