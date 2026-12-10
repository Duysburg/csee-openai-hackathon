# Team briefing: CSEE x OpenAI Hackathon, Munich, 11-12 Dec 2026

5 minutes to read. After that you know the plan, how we split work without merge conflicts, and what to prepare before Friday.

## Schedule
| When | What | Where |
|---|---|---|
| Fri 11.12, 13:30 | Kickoff: partners present challenges, teams form, building starts | Mathäser Filmpalast, Bayerstraße 3-5 |
| Fri-Sat | Building | CSEE Hub, Karlsplatz 5, 4th floor |
| **Sat 12.12, 23:59** | **Demo due (hard).** We submit 30 min early | |
| Sun 13.12 | Demos on stage + awards (finalists only) | |

Not published yet: team size, submission format, and whether code written before the event is allowed. We ask at kickoff. This repo was created from the public, generic template [Duysburg/ai-hackathon-starter](https://github.com/Duysburg/ai-hackathon-starter), so the starting code should count as boilerplate.

## How we work
1. **One task = one file = one owner.** Every task lives in `tasks/T##-slug.md` with exactly one owner and the folders it owns (`paths`). You and your agents edit only your files and your folders. So nobody fights merge conflicts at 2 am.
2. **Agents pass context through the task files.** What you built goes into "For others" (signatures, data shapes, gotchas). What you need goes into *your* "Needs from others". `git pull` is the message bus, no extra tools.
3. **Any agent works.** Claude Code, Cursor and Codex all read `AGENTS.md`. In Claude Code: `/task T07` works on a task by the protocol, `/sync @you` shows what the team needs from you.
4. **Board:** prints itself after every `git pull` (once hooks are installed), or run `uv run board.py`.
5. **All LLM calls go through `ai/llm.py`:** `ask()` for text, `ask_json()` for structured output. OpenAI or Claude via `.env`, traced in Langfuse, cacheable for the demo.
6. **Main stays green and demoable.** Small commits, push often. CI shows lint and tests, it never blocks.

## Before Friday (~20 min)
- [ ] Install [uv](https://docs.astral.sh/uv/) and git; be logged in to GitHub.
- [ ] Clone this repo, then `uv sync` and `uv run pytest -q` (offline, no keys needed).
- [ ] `git config hackathon.handle @your-github-handle` and `uvx pre-commit install`: after every `git pull` you see the board and what teammates need from you. **Required here:** this repo is private, so GitHub push protection is not available. The local gitleaks hook is our only guard against a pushed key.
- [ ] Your coding agent works on your laptop (Claude Code, Cursor or Codex).
- [ ] Optional: an OpenAI API key **with a hard budget limit**, in `.env` (never commit it). The organisers may hand out credits at kickoff.
- [ ] Send your GitHub handle to duy, so you get access to this repo (private).
- [ ] Skim the partners below and bring one idea per partner.

Bring: laptop + charger, headphones, a power strip if you have one.

## Partners (public info, challenges unknown until kickoff)
| Partner | What they do | Likely challenge angle (our guess) |
|---|---|---|
| **OpenAI** (lead) | Models and APIs | Every track: make good use of the OpenAI API |
| **Langfuse** (tech) | Open-source LLM tracing, evals, prompt management | Show traces and evals in the demo |
| **[Spherecast](https://www.ycombinator.com/companies/spherecast)** | YC S24, Munich. "Agnes", an AI supply-chain manager for consumer-goods brands: what to produce, where, how to move inventory across factories, warehouses and sales channels | Demand forecasting or stock-out alerts from messy sales and ERP data; an agent that explains its supply decision |
| **[Lio](https://www.munich-startup.de/en/132627/lio-raises-25-7-million-euros/)** | Munich (ex askLio), $30M Series A led by a16z in 2026. Procurement agents on top of existing ERPs: analyse suppliers, compare offers, run approvals, place orders | Compare supplier offers from PDFs and emails, intake-to-purchase-order agent, negotiation support |
| **[Reonic](https://reonic.com/)** | Augsburg/Berlin. SaaS for solar, heat-pump, storage and wallbox installers: planning, 3D roof design, quotes; 4,500+ customers | Quote or system sizing from photos and documents, heat-load estimates, customer communication |
| **[Marble Cognition](https://siliconangle.com/2026/11/02/marble-cognition-raises-3-75m-for-its-ai-agent-workers-that-watch-and-learn-how-people-work/)** | Munich, CDTM founders, $3.75M pre-seed (Nov 2026). "Marble Coworkers": agents that learn office workflows by watching how people use software | Learn a workflow from a screen recording and replay it; privacy-safe capture of work data |

Our edge to keep in mind: one partner, one real user, one measurable before/after. Security and privacy (especially for Marble-style screen capture) is a story the jury rarely hears.
