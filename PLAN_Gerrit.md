# Gerrit’s plan for "Pet", a desktop coworker that autocompletes repetitive tasks

> Marble Cognition track, "Task Autocomplete for knowledge work". Demo due **Sat 12.12, 23:59** (we submit 23:30).
> Version 3 builds on the [original plan](PLAN.md). Five people work in parallel on real Excel and Chrome, reusable workflow detection, the pet, execution and evaluation. This is a build plan. Platform checks, experiment results and demo milestones still need evidence.

> Challenge briefs: [Marble](docs/Marble%20Make%20It%20Exist%20One%20Pager.pdf) (repo: github.com/marble-company/make-it-hackathon) and [Langfuse, slides 6–7](docs/Langfuse%20at%20the%20CSEE%20%C3%97%20OpenAI%20hackathon.pdf).

## 1. Two ways the pet helps

While watching is on, the pet recognizes familiar work or discovers a new routine, asks before taking over, and remembers only routines the user explicitly saves.

Both interactions are required for the MVP. They share one executor.

| | Recall a saved skill | Discover a new routine |
|---|---|---|
| Evidence | The live task's first steps align with one saved skill, and its data source has the columns the skill needs | Two completed task instances on distinct records align step by step, with no matching skill |
| Ask | “Use your saved outreach routine for the remaining leads?” | “You searched for two leads and sent each a first-name greeting. Should I do that for the other eight?” |
| Approval | Confirm the current scope | Confirm the inferred steps and scope together, or edit and review again |
| After execution | Report results and return control | Report results, then ask “Remember this routine for next time?” |
| Memory | Keep the existing skill unchanged | **Save as skill** persists the approved routine. **Just this once** or closing the prompt discards the candidate. |

Declining either offer leaves the work with the user. Saving never authorizes a future run. A saved skill can be recognized earlier than a new routine because the user already confirmed how it works.

**Demo use case:** a sales rep follows up with people they met at a conference using an Excel list. For each lead they copy the name, search for it in Chrome on a networking site, open the profile, click "Message", write a greeting with the first name and send. After two leads by hand, the pet offers to do the rest. The networking site is our own mock (fictional people, no brand assets), opened in the user's real Chrome. **Transfer test (§9 M3).** Try the same detector on Marble’s invoice desk. Disclose any new adapter or mapping required.

## 2. Stack decision

| Part | Choice | Why |
|---|---|---|
| Sensors, brain, executor | **Python** (one uv project) | macOS signals via PyObjC (NSWorkspace, Accessibility, Quartz event tap, NSPasteboard), Chrome via Playwright `connect_over_cdp`, Excel via AppleScript/xlwings, computer-use fallback via Cua / OpenAI computer-use, LLM calls via `ai/llm.py`. One language for everything that touches data, so schemas are not mirrored. Marble's own starter is Python. |
| Pet window | **Electron + TypeScript + React** | Frameless always-on-top window, tray icon, global shortcut. Marble builds its desktop app in Electron. The pet is a thin UI: it talks to the brain over a localhost WebSocket. |
| LLM | `gpt-6.1-terra` through `ask_json()` | Rule from AGENTS.md: every call is traced, cached and switchable in one place. |
| Vision fallback | OpenAI computer-use model (or the Cua starter) | Optional after M2, gated by specific consent and outcome verification (§15.6). |

Version 1 chose Electron for capture because preload scripts see the DOM of windows we own. Capturing the user's real apps removes that reason.

## 3. Architecture

```
 User's real apps (allowlisted)            Pet (Electron, thin UI)
 ┌──────────────┐ ┌──────────────┐         ┌───────────────────────────┐
 │ Chrome       │ │ Excel        │         │ 🐾 "Do the other 8 leads?" │
 │ (demo profile│ │ leads.xlsx   │         │ [Do all][Next][Edit][Not now]
 └──────┬───────┘ └──────┬───────┘         └─────────────▲─────────────┘
        │ CDP            │ AppleScript                    │ WebSocket (localhost)
 ┌──────▼────────────────▼──────────── sensor/ (Python) ──┼─────────────┐
 │ Optional: frontmost app + window, clicks + AX element,│             │
 │ committed text, shortcuts, clipboard, idle             │             │
 │ Required: Chrome DOM and Excel record inventory       │             │
 │ → redact → Observation stream (events.jsonl)           │             │
 └───────────────────────────┬────────────────────────────┼─────────────┘
                             │ in-process queue           │
 ┌───────────────────────────▼─────────── brain/ (Python) ┴─────────────┐
 │ L1 normalize → SemanticAction (+ value provenance)                   │
 │ L2 segment   → TaskInstance per record (row, ID)                     │
 │ L3 label     → step names from a shared vocabulary (LLM, constrained)│
 │ L4 decide    → recall match | discovery alignment | gate → quiet/offer│
 │ plan, explain, skills store; every LLM call via ai/llm.py → Langfuse │
 └───────────────────────────┬──────────────────────────────────────────┘
                             │ RunPlan
 ┌───────────────────────────▼────────── executor/ (Python) ────────────┐
 │ per step: app adapter (Playwright, AppleScript) → AX action → vision │
 │ verify with the same outcome detector the sensor uses                │
 └──────────────────────────────────────────────────────────────────────┘
```

1. **Notice** human actions in allowlisted apps through scoped Excel and Chrome adapters. Use OS signals for focus and takeover. Test broader capture separately.
2. **Recall or discover** on app-independent `TaskInstance`s. Return at most one suggestion.
3. **Ask** what to run. Show the scope and first draft before execution.
4. **Finish** through real UI actions, pause on ambiguity, verify each outcome and hand back control.
5. **Remember** only after a completed discovery run and an explicit save.

## 4. Repo layout and owners (disjoint `paths`)
| Path | Owner task | What |
|---|---|---|
| `sensor/` | T0007 Notice | Excel and Chrome observation adapters, optional macOS capture, redaction, allowlist, `Observation` schema (`sensor/schema.py`) |
| `brain/`, `ai/prompts/`, `skills/`, `pyproject.toml`, `uv.lock` | T0008 Recall | Normalize, segment, label, decide, plan, explain, skill store, WebSocket server for the pet, all other schemas (`brain/schema.py`) |
| `app/` | T0009 Ask | Electron pet: bubble, choices, editor, run log, skills drawer, watch toggle, tray |
| `executor/` | T0010 Finish | Adapters (Chrome, Excel), AX actions, vision fallback, outcome verification |
| `demo/` | T0010 Finish | Mock networking site, `leads.xlsx`, Chrome demo-profile launcher, recorded fixtures |
| `ai/llm.py` | T0006 (@Duysburg) | Unchanged LLM layer, Langfuse |
| `evals/` | T0011 (@Duysburg) | Datasets, experiments, judges |
| `DEMO.md` | T0005 | Pitch, script, backup recording |

### Five parallel workstreams

One person each takes T0007–T0010. @Duysburg covers T0006 and T0011 together. The board records actual claims. Freeze a sample observation, sheet snapshot, suggestion and result at kickoff. Each owner can work from fixtures until the adjacent component is live.

| Owner | First independent proof | After first integration |
|---|---|---|
| T0007 | Read a selected Excel row and observe one Chrome interaction | Probe AX labels, timing, duplicate events and safe scope changes |
| T0008 | Replay two instances and expose the WebSocket stub | Integrate live execution, save and recall, then test transfer |
| T0009 | Rehearse both flows against a fake server | Polish interruption, progress, handback and the demo recording |
| T0010 | Launch the mock site and send once to a fictional contact | Verify failures, test takeover and prepare invoice desk |
| T0006 + T0011 | Import labeled cases and trace one decision | Run comparisons, audit labels and record the 60-second evidence video |

T0008 coordinates Python dependencies and the launch command. T0007 and T0010 supply dependency lists immediately. T0009 owns npm dependencies. Freeze interface changes through the owning task’s handoff.

## 5. Shared schema (`sensor/schema.py`, `brain/schema.py`, pydantic; the pet gets JSON)

```python
# ---- Notice: one observation from the sensor (app-independent shape) ----
class AppRef(BaseModel):
    bundle_id: str                    # "com.google.Chrome", "com.microsoft.Excel"
    name: str
    app_class: Literal["browser", "spreadsheet", "mail", "chat", "docs", "other"]  # from a bundle-id table

class Target(BaseModel):
    role: str                         # normalized: button, textfield, link, cell, listitem, menuitem, tab, other
    label: str | None                 # accessible name or visible text, max 80 chars
    landmark: str | None             # enclosing pane, form or heading
    path: str | None                  # AX path or CSS selector, only for replay hints
    via: Literal["ax", "dom", "app", "vision"]   # who resolved it; dom/app are richer than ax

class Observation(BaseModel):
    id: str; ts: int; session_id: str
    source: Literal["human", "agent"]
    kind: Literal["focus", "click", "text_commit", "key_command", "copy", "paste",
                  "selection", "navigate", "outcome", "idle"]
    app: AppRef
    context_id: str                  # session-scoped tab or workbook context
    window_title: str | None = None
    url: str | None = None            # browser adapter
    doc_ref: str | None = None        # file or workbook name
    target: Target | None = None
    text: str | None = None           # redacted, max 200 chars; committed field value, copied text, selection value
    text_hash: str | None = None      # session-keyed digest for matching, memory only
    key: str | None = None            # only commands: "Cmd+C", "Cmd+V", "Cmd+S", "Enter", "Tab", "Esc"
    cell: dict | None = None          # {book, sheet, record_id, row, col, header} from the spreadsheet adapter
    outcome: dict | None = None       # {state: verified|failed|unknown, record_id, action_id, evidence}
    enriched: bool = False            # False = universal signals only

# ---- L1/L2: what the brain derives ----
class ValueRef(BaseModel):
    kind: Literal["binding", "constant", "generated", "unknown"]
    source: str | None = None         # binding: "Leads!header=Name"
    transform: str | None = None      # identity | reviewed first_name | lower

class SemanticAction(BaseModel):
    id: str; ts: int; obs_ids: list[str]
    verb: Literal["open", "select", "copy", "paste", "type", "click", "submit", "navigate"]
    app_class: str; domain: str | None  # domain = URL host for browsers, doc_ref for documents
    target_key: str                   # "button:message", "textfield:search": role + normalized label
    value: ValueRef | None
    entity_id: str | None             # record this action is linked to, None = background

class TaskInstance(BaseModel):
    context_id: str
    id: str; entity_id: str; entity_label: str   # "Leads!id=L005", "Anna Müller"
    actions: list[SemanticAction]
    step_labels: list[str]            # L3, one per action, from the shared vocabulary
    status: Literal["open", "suspended", "completed", "abandoned"]
    outcome: dict | None

# ---- Recall / discovery ----
class Step(BaseModel):
    label: str                        # "Search person"
    verb: str; app_class: str; domain: str | None
    target: Target                    # role + label first; path only as a replay hint
    slot: ValueRef | None             # what to put in: column binding, constant or generated text
    optional: bool = False            # seen in only one example
    branch: dict | None = None        # {question, options}: examples diverged here, ask the user
    expect_outcome: str | None        # outcome type that verifies this step

class Origin(BaseModel): mode: Literal["recall", "discover"]; skill_id: str | None = None

class Pattern(BaseModel):
    origin: Origin; id: str; name: str
    similarity: float                 # ranks eligible candidates only (§15.4)
    evidence_instance_ids: list[str]
    source: dict                      # {book, sheet, header_row, columns_used}
    steps: list[Step]
    remaining_entities: list[str]     # rows with filled required columns, not done, not in progress

class Skill(BaseModel):
    id: str; name: str; created_at: int
    trigger: list[str]                # ordered action keys including a distinguishing action
    required_columns: list[str]       # matched by header name, not by column letter
    steps: list[Step]
    message_template: str             # placeholders only for bound values
    sop_markdown: str
    runs: int = 0; seconds_saved: int = 0
```

**Source contract.** T0007 provides `snapshot(scope) → {revision, columns, records:[{id, fields, status}]}`. Use a unique lead ID column and current workbook/sheet identity. Row number is a lookup hint. Reject duplicate IDs, missing headers and changed bindings. T0008 excludes completed, pending, unresolved and in-progress records. Missing inventory allows observation only. Never infer unseen rows from clipboard history.

**Pet contract.** T0008 serves a loopback WebSocket at `/pet` on port 8787 with a per-launch token and expected client origin. T0009 consumes JSON. Correlate messages by sessionId, suggestionId and runId as applicable. Reject stale or repeated decisions.

- `watch:toggle` selects workbook, sheet, browser profile, tab and permitted origin. `watch:state` shows actual capture status.
- `pet:suggest` carries origin, optional skillId, explanation, eligible count, nullable traceId and choices. `pet:shown` acknowledges display. `pet:choice` returns traceId, choice (`do_all`, `next_one`, `edit_message`, `not_now`, `never`) and optional editedTemplate. Log display and dismissal independently.
- `run:preview` shows the template, first draft, variable fields, recipients and planned status writes. `run:approve` binds runId and draftVersion to that scope. Edits or changed recipients invalidate approval. Free-form drafts outside the approved template need individual review.
- `run:progress`, `run:paused` and `run:resume` carry runId, recordId and stepId. Resolve choices with a matching pause ID. `run:cancel` blocks further actions. `run:done` reports origin, status, verified, failed, unknown and skipped IDs, evidence and summary. Counts come from disjoint record sets.
- `skills:decision` accepts a single save decision for a completed discovery with at least one verified success. Discard on dismissal, failure or cancellation. `skills:list` exposes reusable templates only. Never persist recipients, run-specific source paths, row values or one-off profile choices in skills.

## 6. When the pet helps and when it stays quiet

All of it runs in one deterministic function, `brain.decide(state) -> Decision`, traced as one Langfuse trace (§14). The sensor only supplies facts; the LLM never decides whether to interrupt.

- **Watching is opt-in.** Tray toggle and `Cmd+Shift+.`; a visible dot on the pet while it records. Off = the sensor does not even subscribe to events.
- **Recall first.** Require one uniquely matching saved workflow, a bound record, compatible columns and a distinguishing action. Copy and search alone could mean research. Opening the intended profile and targeting Message distinguishes outreach. If two skills still match, wait. Never rediscover a muted skill.
- **Discovery.** Require two distinct verified examples and the §15.4 checks. Two is the minimum for comparison, never proof that every shared literal is intentional.
- **Timing.** For recall, allow a pause at the distinctive action before typing, including an empty compose panel. For discovery, wait for a verified outcome or return to the source after completion. For both, require eligible records and a two-second idle starting point. Suppress on typing, pending edits, blocking dialogs, scope exit or active execution. Recheck before display.
- **Back off.** Start with a five-minute per-routine cooldown and ten minutes after dismissal. “Never” stores only a suppression key. Apply across both modes. Keep requested clarifications and save decisions available. Test timing, prefix ambiguity and cooldowns against labeled sessions.
- **Control.** Pause before ambiguity. User takeover, Esc, scope loss or disconnect stops dispatch before the next action. Reconcile any in-flight send before reporting.

## 7. Privacy and scope

- Require the selected workbook and sheet, dedicated Chrome profile, approved tab and exact demo origin. A browser bundle ID alone grants nothing. On scope loss emit only an anonymous pause, suspend capture and invalidate pending suggestions.
- Read only approved source columns and committed values from designated fields. Exclude credentials, payment inputs and unrelated tabs before reading. No raw keystrokes or global clipboard history. Associate a copy with a confirmed in-scope source event, otherwise ignore it. Keep raw values in memory.
- Use session memory by default. Persist only explicitly captured, redacted synthetic fixtures. Export sanitized diagnostic fields to Langfuse and minimal approved inputs via `ai/llm.py`. Explain diagnostic retention separately. “Just this once” discards the skill candidate. Clear session data on stop and offer a local discard control.
- No screenshots while watching. Any later vision test requires separate consent, scoped capture and an approved run.

## 8. Modules in detail

### T0007 Notice: sensor (`sensor/`)
- Read selected record, header and inventory through Excel automation. Launch or attach to T0010’s dedicated Chrome profile via Playwright CDP. Observe semantic actions on permitted pages only. Use §15.5 for confirmation.
- Emit redacted observations and snapshots through the queue. Route agent results to verification only. Deduplicate DOM and AX observations by target, context and action.
- In parallel after the first adapter proof, test PyObjC focus, AX labels and Quartz takeover on the demo machine. `--no-enrich` measures observation coverage only. Disable execution without verified source and destination capabilities.
- **Done when** a manual lead produces a scoped trace with verified outcome and switching to a private tab produces no content.

### T0008 Recall: brain (`brain/`, `ai/prompts/`, `skills/`, `pyproject.toml`, `uv.lock`)
- L1–L4 as in §15, `decide()`, `/plan` drafts one message per remaining record with `ask_json`, `/explain` writes summary + SOP, skill store in `skills/*.json` + `.md`.
- Develop against `demo/fixtures/*.jsonl` (recorded `Observation` streams) before the live sensor works.
- **Done when:** the two-leads fixture yields two completed instances, an eligible pattern with explained bindings and the correct remaining rows; the noisy fixture (browsing, abandoned draft, repeated searches) yields `quiet`; after an explicit save and restart, a fresh sheet with reordered columns yields recall with the saved skill ID.

### T0009 Ask: pet UI (`app/`)
- Electron window, React: idle pet, recording dot, DM-style bubble with choices, inline editor, run progress ("✓ Anna Müller, ✓ Tom Becker, ⏸ Jan Weber: two profiles, which one?"), save prompt only after an eligible discovery run, skills drawer.
- Talks only WebSocket (§5). Build first against a fake server that replays a script.
- **Done when:** scripted tests cover declining execution, saving, declining save and recall without a save prompt.

### T0010 Finish: executor + demo (`executor/`, `demo/`)
- Adapter execution (§15.6), verification per record, pause and resume, `Esc` and human-input stop, `RunReport`.
- `demo/`: mock networking site (search, results, profile, "Message", dialog with send; two people with the same name; one missing profile in a separate failure fixture), `leads.xlsx` with 10 fictional leads, a script that starts the demo Chrome, recorded fixtures (`two-leads`, `noisy`, `fresh-sheet-reordered`).
- **Done when:** given a pattern and 8 rows, verify eight successes on the happy path including one resolved ambiguity. Separately test missing profile, timeout, cancellation and repeated approval with no duplicate sends.

## 9. Milestones (Munich time)
| When | Milestone | Proof |
|---|---|---|
| **Fri 23:30** | **M0 walking skeleton:** Excel snapshot and Chrome event independently proven. Replay a fixture through the brain to the pet and trace it. Run §16 probes in parallel. | 30-s recording, tag `demo-ok-0` |
| **Sat 10:00** | **M1 notice + segment:** Live adapters produce two verified instances and an offer. Compare the recorded fixture. | Fixture test green |
| **Sat 11:30** | **Evaluation baseline** on `decide()` with the frozen cases (§14). | Dataset run in Langfuse |
| **Sat 12:00** | **First live run and scope freeze.** Approve one unseen lead and verify delivery. | Recipient evidence and Excel readback |
| **Sat 14:00** | **Memory.** Restart and recall on a reordered sheet. | Repeat with save declined and verify no skill |
| **Sat 16:00** | **M2 end-to-end:** live discovery → approve first draft → rest done in real Chrome → one pause → report → explicit save → recall on a fresh sheet. Test the no-save branch too. | Tag `demo-ok-1` |
| **Sat 18:00** | **Evaluate the fix.** Same cases, paired comparison. | Two dataset runs compared |
| **Sat 19:00** | **M3 stretch:** Marble's invoice desk in Chrome, discovered with no code change. | Recording |
| **Sat 20:00** | **Feature freeze.** Bugs, polish, `LLM_CACHE=on` rehearsal, backup recording, README, Langfuse video, pitch deck. | `DEMO.md` checklist |
| **Sat 23:30** | **Submit.** | |

## 10. Demo script (draft for T0005)

1. **Discover.** Empty skill library, watching on. Browse a few profiles: the pet stays quiet. In Excel copy a lead name, search it in Chrome, open Message, send a greeting. Repeat for a second lead.
2. At the break the pet explains the steps it saw and the columns it will use. **Do all 8**, review the first draft, approve. A separate rehearsal checks that **Not now** causes zero sends and no save prompt.
3. The pet pauses on the two Jan Weber profiles; pick one. Show verified outcomes and the rows marked in Excel, then **Save as skill**. Rehearse **Just this once** separately and verify a restart shows no saved routine.
4. **Recall.** Open a fresh sheet of five different leads with the columns in another order. Start the first message by hand. At the empty compose panel, before typing, the pet offers the saved routine for the other four. Approve, verify only those four recipients, final report, no save prompt.
5. (Stretch) Same pet, Marble's invoice desk: two follow-ups by hand, the pet offers the rest and asks at the branch "reminder or schedule?".

## 11. Cut list (in this order if we are late)

Protect both flows, workbook inventory, scoped Chrome execution, consent, ambiguity handling, verification and the evaluation replay. Keep a working build tagged before adding experiments.

1. Defer vision execution and generic AX replay if platform probes fail.
2. Drop the skills drawer, then reduce batch size while retaining ambiguity.
3. If Excel automation fails, explicitly import a fresh workbook snapshot with stable IDs and recheck it before execution. Report results without promising live Excel writes. If CDP capture fails, instrument the mock page and disclose it.
4. Replay recorded discovery observations only as a disclosed backup. Show live approval, execution and fresh-data recall. Keep the invoice transfer test independent of the primary recording.

## 12. Stretch (only after M2)
Marble invoice desk (M3); more app classes in the bundle table (Mail, Slack); recurring time-based offers; after-review from per-record screenshots; time-saved dashboard.

## 13. Open questions for the team
- Confirm individual claims for the four open roles and the demo laptop. Record platform probe results in the owning task, including unavailable capabilities.

- Upload channel for Marble video, code + README, pitch deck and the separate Langfuse recording.

## 14. Langfuse challenge — does the pet know when to help?

The judges look for fit to the product and evidence of real improvement. Our test is whether the pet interrupts less during unrelated work while still recognizing genuine opportunities, and whether it finds the right task boundaries in noisy real activity.

### Instrument the decision, including silence
- One trace per decision pipeline invocation: root `pet-suggestion`, children `segment-tasks` (code), `label-steps` (LLM), `detect-pattern` (alignment and recall match, code), `gate` (code). Quiet decisions are traced too, with the reason. Draft and explain traces link by session, suggestion ID and run ID. Session = watch period.
- T0009 emits `pet:shown` and `pet:choice` via WebSocket. T0008 forwards these to the same scoring handler as `POST /feedback` for T0011. Carry traceId through both paths and deduplicate by event ID. The UI never needs a second transport. Distinguish withheld, displayed, dismissed and missing telemetry.

- T0010 supplies verified outcomes per record. Never infer success from a click.
- A missing trace is counted as missing telemetry, never as intentional silence. Evidence runs with `LLM_CACHE` off.

### Cases
Freeze 50 labeled cases by 11:30. Generate 30 development variants from three recorded workflows, add 10 adversarial regression cases and collect 10 independent held-out runs from teammates using different workbooks and action sequences. Keep variants of each seed together. T0011 holds back the last ten until the fix is frozen. If coverage falls short, report actual counts.

Each case specifies initial skills, source snapshot, ordered observations, expected instance boundaries and field bindings, allowed offer windows, mode and skill ID, scripted responses and independently checked final state. Include watch-off cases outside telemetry. Directly inspect the mock conversation and workbook for delivery ground truth.

| Scenario | Check |
|---|---|
| Saved workflow | Correct skill, fresh recipients despite reordered columns |
| New repetition | Two completed instances, correct steps and bindings |
| Unrelated activity | Browsing, repeated searches, abandoned drafts stay quiet |
| Interleaved work | Two records in parallel or an interruption mid-task still segment correctly |
| Ambiguity | Competing skills stay quiet; duplicate profiles pause |
| Interruption | Typing, dismissal, cooldown, cancellation respected |
| Execution failure | Missing confirmation never counted as success |
| Consent and privacy | Watch off, rejected execution, one-time use, redaction, non-allowlisted app |

Use Marble invoice examples as a separate transfer test. Check that external labels map to our actions before scoring. Exclude ground-truth IDs from model inputs.

### Score behavior and prove improvement
1. Freeze a simple repeated-action baseline. Compare it with provenance matching, then add verified outcomes and context boundaries. Replay the same cases and change one factor per comparison. Use recorded label outputs for deterministic comparisons, then repeat representative runs live. Evaluate risky baseline behavior offline only.
2. Report raw counts by split and mode. Binding precision is correct links over predicted links. Score boundary F1 on labeled record and event IDs. False interruption rate is displayed offers at quiet checkpoints over all quiet checkpoints. Opportunity recall is correctly timed and matched offers over eligible opportunities, counting each once. Also report correct saved-skill IDs, verified completions per approved record and unsupported success claims per claimed success. Empty denominators are unavailable.
3. Keep T0011 scores. Assert zero unauthorized writes, duplicate sends, cross-scope capture and missed required pauses. Use Luna through `ai/llm.py` to flag unsupported inferred steps or summaries. Check five judgments manually. Jev is an optional independent judge if available. Neither controls live behavior.
4. Trace a real failure, freeze the fix and compare baseline and revised behavior on the untouched ten. Report regressions and missing telemetry. A declined save is a preference, not evidence of failure.
5. **60-second video.** Show the failure (0–10 s), trace and cause (10–25), changed rule and replay (25–40), paired counts including missed opportunities (40–55), and the observed user impact (55–60). No simulated improvement claims.

## 15. App-independent task detection

Follow values from source records into destination fields. The detector consumes normalized observations. Enumerating work and verifying delivery require explicit adapter capabilities. Broader macOS observation is a parallel experiment.

### 15.1 Signals we track

| # | Signal | Candidate OS signal | Adapter evidence | Used for | MVP |
|---|---|---|---|---|---|
| S1 | Frontmost app, window title | NSWorkspace + AX `AXTitle` | URL (CDP), workbook (AppleScript) | Context, app class, leaving the task | need |
| S2 | Click + element | Event tap + AX element at point: role, label, parent chain | DOM role, accessible name, selector | Actions, target descriptors for replay | need |
| S3 | Committed text | AX `AXValue` of the field on blur / Enter | DOM input value | Value provenance, generated slots | need |
| S4 | Command keys | Event tap: Cmd+C/V/S/Z, Enter, Tab, Esc | – | Copy/paste/submit/save, undo signals failure | need |
| S5 | Clipboard copy | Scoped copy event only | Source cell (Excel), source element (DOM) | Provenance: the strongest cross-app link | need |
| S6 | Selection | AX selected text | Excel: sheet, address, value, header | Entity anchor (record) | need (Excel) |
| S7 | Navigation / open | Window title change | URL change (CDP), file open | Step boundaries, domain | need |
| S8 | Outcome | UI changes prompt a check | Correlated confirmation (§15.5) | Task end, verified success | need |
| S9 | Idle / typing | `CGEventSourceSecondsSinceLastEventType`, recent key events | – | Break detection, gate | need |
| S10 | Modal open | AX role `AXSheet`/`AXDialog` in focused window | DOM `[role=dialog]` | Gate: never interrupt a dialog | need |
| S11 | Agent vs human | Event source tag / agent-owned interval | Runner action IDs | Exclude agent actions, detect takeover | need |
| S12 | Undo / delete after action | Cmd+Z, clearing a field | – | Mark the previous step unreliable | nice |
| S13 | Approved run crop | Explicit opt-in | – | Optional vision test | stretch |
| S14 | File events | FSEvents in the working folder | – | Outcome for save/export tasks | nice |

What we deliberately do **not** track: raw keystrokes, mouse movement, screenshots while watching, non-allowlisted apps beyond their class.

### 15.2 Normalize and bind

Collapse click/focus duplicates in the same context. Read a committed field once. Keep application class, approved origin, tab, enclosing landmark, role and normalized label. Replace proven record values with placeholders. Keep runtime locators separate from reusable keys. Send agent observations to verification, never into human examples.

A selected source record and a correlated copy/paste provide strong evidence. Prefer an exact unique normalized match within the active context. Retain all plausible IDs when names collide. First words, substring matches and common company names can propose a transformation but cannot identify a recipient. “May I ask?” must never select a lead named May. Show the proposed greeting rule and examples for review. Ask when titles, compound names or ambiguous columns make it uncertain.

### 15.3 Segment records

Keep open instances keyed by stable record ID and destination context. Suspend A when the user switches to B. Resume A only on a verified link to A. Attach unbound actions such as Message only inside a uniquely linked profile or conversation. Never attach by recency alone. A tab switch by itself supplies no proof of identity.

A verified outcome completes the instance. Explicit cancel or watch-off abandons unfinished examples. Idle suspends the instance and requires context revalidation. Test a long read, A→B→A, a canceled draft, two same-name records and an unrelated search. If ambiguous, stay quiet.

### 15.4 Infer, compare and decide

1. T0008 calls `ask_json` on redacted evidence to propose the intent, step labels, column bindings, transformations, template, expected result and uncertainties. Require evidence IDs. Validate all columns, transforms and actions against permitted capabilities. A model label cannot authorize a destination or action.
2. Align by verb, role, landmark and normalized target within compatible origins. Separate bound values, reviewed constants and generated template slots. Diverging consequential actions require clarification. Never silently replay an optional send. Reject literal carryover of a previous recipient.
3. For discovery require two verified outcomes on distinct IDs, compatible action order and outcome, at least one unambiguous source-to-destination binding, no unresolved material conflict and eligible remaining work. A generated greeting does not reduce binding coverage. Offer the inferred template for confirmation. Rank eligible patterns by matched required steps divided by the longer required sequence length. An empty sequence is ineligible. A tie stays quiet. This similarity is not a probability.
4. For recall, compare the live prefix against stable keys and required headers. Wait for a distinguishing action (§6). Match reordered columns by unique header. Exclude completed, unresolved, in-progress and already contacted IDs. Test shared prefixes and a fresh sheet after restart. Never reuse old recipient IDs.

### 15.5 Verify outcomes

Use one result contract for human and agent actions, with evidence specific to the operation. Capture recipient and conversation identity plus pre-action state. A new matching outgoing message in the intended conversation after the action verifies the mock send. An explicit rejection is failed. Missing or conflicting evidence is unknown. A generic HTTP 2xx, cleared field, closed dialog, navigation or timer expiry only triggers a check.

Keep a local action ledger keyed by scope, record and operation. Mark pending before dispatch. Never blindly retry pending or unknown sends, even after restart. Reconcile against conversation state and ask if unresolved. Write Excel status only after verified delivery and rechecking the stable ID. Read back the cell separately. A failed workbook update must never resend a message. Report delivery and write-back independently. Retain only minimal deduplication metadata with disclosed retention and deletion controls.

### 15.6 Execute

Use Playwright in the selected demo tab and Excel automation in the approved workbook. Before each side effect recheck target identity, scope, user control, approval version and ledger. Pause on multiple results, missing targets or changed data. Allow skip or cancel. Identify expected runner events by correlated actions. Unexplained input stops dispatch. Handle pause-dialog responses as control events. Do not mask an entire interval as agent activity.

After adapter success, probe AX resolution by scoped landmark and role. Keep vision experiments separately approved. Never switch replay methods after an uncertain send.

## 16. Platform checks and decision gates

Run the first checks concurrently on the demo laptop. Each owner logs the actual result and fallback before claiming readiness.

| Owner | Probe | Pass condition or fallback |
|---|---|---|
| T0007 | Excel selection, inventory and reorder | Stable IDs, headers, eligible count and selected row agree. Otherwise use explicit snapshot import |
| T0010 | Dedicated Chrome profile, CDP and mock conversation | One unseen recipient verified, cancel and analytics-only POST never count. Instrument the mock if needed |
| T0008 | Replay binding, timing and memory cases | Generated greeting accepted, duplicate names unresolved, only explicit save survives restart |
| T0009 | Fake WebSocket and real handback | Stale approval rejected, scope loss stops dispatch, no save prompt on recall |
| T0011 | Trace and score a positive and quiet decision | Both visible with correct reason and ID. Missing telemetry fails the evidence check |

**Broader capability track.** After the first proofs, T0007 measures Chrome and Excel AX label coverage, event latency and permission behavior after relaunch. T0010 tests tagged input versus real takeover and ambiguous targets. Keep the adapter route available throughout. If generic capture cannot identify a control, record that limitation. For M3, use a browser list with stable invoice IDs, inspect the branch and document any adapter changes. Claim transfer only for demonstrated behavior.
