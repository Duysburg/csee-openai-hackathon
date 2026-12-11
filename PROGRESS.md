# Progress

> Single source of team state. Keep it short: link to tasks, do not copy them.

## Status
- **Phase:** kickoff | build | polish | demo-ready
- **Demo works end-to-end:** no
- **Top risk right now:** _(one line)_

## Timeline
| When | What |
|---|---|
| Kickoff | Pick challenge, team, pitch, stack. Fill `AGENTS.md` → The project. One task file per person in `tasks/` (T0002). Everyone runs `uv run smoke.py`. |
| Kickoff + ~6 h | Walking skeleton: UI → backend → `ask()`, deployed or runnable on one laptop. |
| Deadline - 12 h | **Scope freeze.** Core flow works. Cut anything not in the demo path. |
| Deadline - 4 h | **Feature freeze.** Only bug fixes, demo script, video, README. |
| Deadline | **Demo due (hard).** Submit 30 min early. |

## Team
| Who | Focus | Contact |
|---|---|---|
| | | |

## Decisions
- _(YYYY-MM-DD HH:MM, decision, why)_

## Log
- _(HH:MM, @who, what changed for the team)_

## Demo checklist
- [ ] Core flow works on a clean machine / the deployed URL
- [ ] Demo script in `DEMO.md` rehearsed twice, once with `LLM_CACHE=on`
- [ ] Backup: screen recording of the working demo
- [ ] README: what it is, how to run, team, partner challenge
- [ ] Submission done (format per organisers) _(fill in at kickoff)_
- [ ] No secrets in the repo (`git log -p | grep -i key` sanity check)
