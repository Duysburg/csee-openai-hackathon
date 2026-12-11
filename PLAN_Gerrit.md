# Gerrit’s plan for "Pet", a desktop coworker that autocompletes repetitive tasks

> Marble Cognition track, "Task Autocomplete for knowledge work". Demo due **Sat 12.12, 23:59** (we submit 23:30).
> This proposal extends the [original plan](PLAN.md). Version 2 (Fri 22:45) drops the sandboxed Electron workspace: the pet watches and drives the user's **real Chrome and Excel**, and its task detection works on app-independent signals (§3, §5, §15). §16 explains every design decision and invites critique.
> T0007–T0010 own the product, T0006 tracing, T0011 evaluation and the one-minute Langfuse video. Everything below is a proposed implementation contract until the owners accept it.
>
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

**Demo use case:** a sales rep has a lead list in Excel. For each lead they copy the name, search for it in Chrome on a networking site, open the profile, click "Message", write a greeting with the first name and send. After two leads by hand, the pet offers to do the rest. The networking site is our own mock (fictional people, no brand assets), opened in the user's real Chrome. **Proof of app independence (stretch, §9 M3):** the same pipeline, without code changes, learns Marble's invoice follow-up on their invoice desk.

## 2. Stack decision

| Part | Choice | Why |
|---|---|---|
| Sensors, brain, executor | **Python** (one uv project) | macOS signals via PyObjC (NSWorkspace, Accessibility, Quartz event tap, NSPasteboard), Chrome via Playwright `connect_over_cdp`, Excel via AppleScript/xlwings, computer-use fallback via Cua / OpenAI computer-use, LLM calls via `ai/llm.py`. One language for everything that touches data, so schemas are not mirrored. Marble's own starter is Python. |
| Pet window | **Electron + TypeScript + React** | Frameless always-on-top window, tray icon, global shortcut. Marble builds its desktop app in Electron. The pet is a thin UI: it talks to the brain over a localhost WebSocket. |
| LLM | `gpt-6.1-terra` through `ask_json()` | Rule from AGENTS.md: every call is traced, cached and switchable in one place. |
| Vision fallback | OpenAI computer-use model (or the Cua starter) | Only when no adapter and no accessibility element can perform a step (§15.6). |

Version 1 chose Electron for capture because preload scripts see the DOM of windows we own. Capturing the user's real apps removes that reason (§16 D1).

## 3. Architecture

```
 User's real apps (allowlisted)            Pet (Electron, thin UI)
 ┌──────────────┐ ┌──────────────┐         ┌───────────────────────────┐
 │ Chrome       │ │ Excel        │         │ 🐾 "Do the other 8 leads?" │
 │ (demo profile│ │ leads.xlsx   │         │ [Do all][Next][Edit][Not now]
 └──────┬───────┘ └──────┬───────┘         └─────────────▲─────────────┘
        │ CDP            │ AppleScript                    │ WebSocket (localhost)
 ┌──────▼────────────────▼──────────── sensor/ (Python) ──┼─────────────┐
 │ Universal: frontmost app + window, clicks + AX element,│             │
 │ committed text, shortcuts, clipboard, idle             │             │
 │ Enrichers: Chrome DOM/URL/network, Excel cell+header   │             │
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

1. **Notice** human actions in allowlisted apps through universal OS signals, enriched where an app adapter exists.
2. **Recall or discover** on app-independent `TaskInstance`s. Return at most one suggestion.
3. **Ask** what to run. Show the scope and first draft before execution.
4. **Finish** through real UI actions, pause on ambiguity, verify each outcome and hand back control.
5. **Remember** only after a completed discovery run and an explicit save.

## 4. Repo layout and owners (disjoint `paths`)
| Path | Owner task | What |
|---|---|---|
| `sensor/` | T0007 Notice | Sensor daemon: universal signals, Chrome and Excel enrichers, redaction, allowlist, `Observation` schema (`sensor/schema.py`) |
| `brain/`, `ai/prompts/` | T0008 Recall | Normalize, segment, label, decide, plan, explain, skill store, WebSocket server for the pet, all other schemas (`brain/schema.py`) |
| `app/` | T0009 Ask | Electron pet: bubble, choices, editor, run log, skills drawer, watch toggle, tray |
| `executor/` | T0010 Finish | Adapters (Chrome, Excel), AX actions, vision fallback, outcome verification |
| `demo/` | T0010 Finish | Mock networking site, `leads.xlsx`, Chrome demo-profile launcher, recorded fixtures |
| `ai/llm.py` | T0006 (@Duysburg) | Unchanged LLM layer, Langfuse |
| `evals/` | T0011 (@Duysburg) | Datasets, experiments, judges |
| `DEMO.md` | T0005 | Pitch, script, backup recording |

T0007 and T0010 task files still describe the version 1 sandbox; their owners update titles and `paths` when they accept this plan.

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
    path: str | None                  # AX path or CSS selector, only for replay hints
    via: Literal["ax", "dom", "app", "vision"]   # who resolved it; dom/app are richer than ax

class Observation(BaseModel):
    id: str; ts: int; session_id: str
    source: Literal["human", "agent"]
    kind: Literal["focus", "click", "text_commit", "key_command", "copy", "paste",
                  "selection", "navigate", "outcome", "idle"]
    app: AppRef
    window_title: str | None = None
    url: str | None = None            # browser enricher
    doc_ref: str | None = None        # file or workbook name
    target: Target | None = None
    text: str | None = None           # redacted, max 200 chars; committed field value, copied text, selection value
    text_hash: str | None = None      # sha1 of normalized full text, for provenance when text is truncated
    key: str | None = None            # only commands: "Cmd+C", "Cmd+V", "Cmd+S", "Enter", "Tab", "Esc"
    cell: dict | None = None          # {book, sheet, row, col, header} from the spreadsheet enricher
    outcome: dict | None = None       # {type: sent|saved|submitted|created, evidence: str, confidence: float}
    enriched: bool = False            # False = universal signals only

# ---- L1/L2: what the brain derives ----
class ValueRef(BaseModel):
    kind: Literal["binding", "constant", "generated", "unknown"]
    source: str | None = None         # binding: "Leads!header=Name"
    transform: str | None = None      # identity | first_token | last_token | lower | contains

class SemanticAction(BaseModel):
    id: str; ts: int; obs_ids: list[str]
    verb: Literal["open", "select", "copy", "paste", "type", "click", "submit", "navigate"]
    app_class: str; domain: str | None  # domain = URL host for browsers, doc_ref for documents
    target_key: str                   # "button:message", "textfield:search": role + normalized label
    value: ValueRef | None
    entity_id: str | None             # record this action is linked to, None = background

class TaskInstance(BaseModel):
    id: str; entity_id: str; entity_label: str   # "Leads!row=5", "Anna Müller"
    actions: list[SemanticAction]
    step_labels: list[str]            # L3, one per action, from the shared vocabulary
    status: Literal["open", "completed", "abandoned"]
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
    confidence: float                 # computed in code (§15.4), never reported by the LLM
    evidence_instance_ids: list[str]
    source: dict                      # {book, sheet, header_row, columns_used}
    steps: list[Step]
    remaining_entities: list[str]     # rows with filled required columns, not done, not in progress

class Skill(BaseModel):
    id: str; name: str; created_at: int
    trigger: list[str]                # first k step labels + target keys, for prefix matching
    required_columns: list[str]       # matched by header name, not by column letter
    steps: list[Step]
    message_template: str             # placeholders only for bound values
    sop_markdown: str
    runs: int = 0; seconds_saved: int = 0
```

`Suggestion`, `RunReport` and `StepResult` keep their version 1 fields (`traceId`, `origin`, choices, `rowsDone`, `rowsSkipped`, `summary`). Choice IDs are `do_all`, `next_one`, `edit_message`, `not_now`, `never`, so T0011 scores need no mapping.

**Pet ⇄ brain (WebSocket `ws://127.0.0.1:8787/pet`, owned by T0008):** `watch:toggle`, `watch:state`, `pet:suggest`, `pet:choice` ({suggestionId, traceId, choice, editedTemplate?}), `run:approve` ({runId, draftVersion}), `run:cancel`, `run:progress`, `run:paused` ({step, question, options}), `run:resume`, `run:done`, `skills:decision` ({runId, save}), `skills:list`. Edits invalidate earlier approval. A run is bound to the reviewed draft version and the eligible entities. Only a completed discovery with at least one verified success can be saved, once. Never store recipients, evidence or one-off choices in a skill.

## 6. When the pet helps and when it stays quiet

All of it runs in one deterministic function, `brain.decide(state) -> Decision`, traced as one Langfuse trace (§14). The sensor only supplies facts; the LLM never decides whether to interrupt.

- **Watching is opt-in.** Tray toggle and `Cmd+Shift+.`; a visible dot on the pet while it records. Off = the sensor does not even subscribe to events.
- **Recall first.** Offer a saved skill when the live instance's first k=3 steps align with its trigger, at least one of them is a data-linked step (a value from a bound column), the source has all required columns, and at least one other eligible record remains. The in-progress record is excluded from the batch.
- **Discover second.** With no matching skill, require two completed instances on distinct records that align (§15.4) with confidence ≥0.75. Ignore agent actions. Several matching skills, weak evidence or no eligible records → stay quiet. A muted skill cannot reappear as a discovery.
- **Only at a break**, all from universal signals: the last instance just reached an outcome, or the user returned to the source document; no key event for 2 s; focused element is not a text field with uncommitted text; no modal dialog open (AX role `AXSheet`/`AXDialog`).
- **Back off:** "Not now" mutes that pattern for 10 minutes, "Never" for good. At most one unsolicited offer per five minutes per watch session. Approval, clarification and save prompts belong to the active run and bypass this limit.
- **Ask before the uncertain step:** the first draft is shown for approval; a `branch` step, a generated slot without a template, or an ambiguous target (two matching elements) pauses and asks.
- **Hand back control:** real human input during a run (§15.6) or `Esc` stops the executor after the current step; it reports what it did.

## 7. Privacy

Capturing real apps is far more sensitive than our own sandbox, so the sensor enforces this before anything is stored:
- **App allowlist by bundle ID** (demo: Chrome with the demo profile, Excel). Other apps produce only an anonymous `focus` observation (app class, no title, no text), which is enough to know the user left.
- **Never read secure fields:** AX role `AXSecureTextField`, DOM `input[type=password]`, `autocomplete="cc-*"`.
- **No keystroke log.** Only the committed value of a field when it loses focus or on Enter, capped at 200 characters, plus command shortcuts.
- **Clipboard** only when copied from an allowlisted app: first 80 characters and a hash.
- **Screenshots** only for the vision fallback during an approved run, never while watching.
- Observations stay local (`~/Library/Application Support/pet/events.jsonl`). The brain sends OpenAI only normalized actions and the record fields it needs. Demo and traces use fictional data only.

## 8. Modules in detail

### T0007 Notice: sensor (`sensor/`)
- **Universal layer (macOS, PyObjC):** NSWorkspace frontmost-app notifications and window title (AX `AXFocusedWindow` → `AXTitle`); Quartz event tap (listen-only) for mouse down and key down; on each click `AXUIElementCopyElementAtPosition` → role, title/description/value, parent chain; on focus loss of a text field read `AXValue` once → `text_commit`; NSPasteboard `changeCount` poll every 250 ms → `copy`; Cmd+V → `paste` with the focused element; idle from `CGEventSourceSecondsSinceLastEventType`.
- **Chrome enricher:** demo Chrome starts with `--remote-debugging-port=9222 --user-data-dir=<demo profile>` (current Chrome refuses CDP on the default profile). Playwright `connect_over_cdp`, `add_init_script` + `expose_binding` report clicks, inputs and submits with ARIA role and accessible name; URL changes; network responses to POSTs for outcome evidence. Observations from CDP replace the AX version of the same click (match by timestamp ±150 ms).
- **Excel enricher:** on each click, key command or copy inside Excel, run one AppleScript: workbook, sheet, address and value of the selection, and the header in row 1 of that column → `selection` with `cell`.
- **Outcome detector** (shared with the executor, §15.5).
- Redaction and allowlist (§7) before writing. Tag events in agent-owned intervals as `source: agent` (§15.6).
- **Done when:** with watch on, doing one lead by hand across Excel and Chrome writes clean observations including one `outcome`, with and without enrichers (`--no-enrich`).

### T0008 Recall: brain (`brain/`, `ai/prompts/`)
- L1–L4 as in §15, `decide()`, `/plan` drafts one message per remaining record with `ask_json`, `/explain` writes summary + SOP, skill store in `skills/*.json` + `.md`.
- Develop against `demo/fixtures/*.jsonl` (recorded `Observation` streams) before the live sensor works.
- **Done when:** the two-leads fixture yields two completed instances, a pattern with confidence ≥0.75 and the correct remaining rows; the noisy fixture (browsing, abandoned draft, repeated searches) yields `quiet`; after an explicit save and restart, a fresh sheet with reordered columns yields recall with the saved skill ID.

### T0009 Ask: pet UI (`app/`)
- Electron window, React: idle pet, recording dot, DM-style bubble with choices, inline editor, run progress ("✓ Anna Müller, ✓ Tom Becker, ⏸ Jan Weber: two profiles, which one?"), save prompt only after an eligible discovery run, skills drawer.
- Talks only WebSocket (§5). Build first against a fake server that replays a script.
- **Done when:** scripted tests cover declining execution, saving, declining save and recall without a save prompt.

### T0010 Finish: executor + demo (`executor/`, `demo/`)
- Resolution ladder per step (§15.6), verification per record, pause and resume, `Esc` and human-input stop, `RunReport`.
- `demo/`: mock networking site (search, results, profile, "Message", dialog with send; two people with the same name; one lead without a profile), `leads.xlsx` with 10 fictional leads, a script that starts the demo Chrome, recorded fixtures (`two-leads`, `noisy`, `fresh-sheet-reordered`).
- **Done when:** given a pattern and 8 rows, it messages all 8 in real Chrome, marks each row in Excel, pauses once on the ambiguous lead and returns a verified `RunReport`.

## 9. Milestones (Munich time)
| When | Milestone | Proof |
|---|---|---|
| **Fri 23:30** | **M0 walking skeleton:** sensor writes focus, click+AX and clipboard observations from Chrome and Excel; brain receives them and returns a dummy suggestion through `ask_json` (visible in Langfuse); pet shows the bubble. | 30-s recording, tag `demo-ok-0` |
| **Sat 10:00** | **M1 notice + segment:** Chrome and Excel enrichers; the two-leads fixture produces two `TaskInstance`s and a `Pattern`. | Fixture test green |
| **Sat 11:30** | **Evaluation baseline** on `decide()` with the frozen cases (§14). | Dataset run in Langfuse |
| **Sat 12:00** | **Scope freeze.** | `PROGRESS.md` decision line |
| **Sat 16:00** | **M2 end-to-end:** live discovery → approve first draft → rest done in real Chrome → one pause → report → explicit save → recall on a fresh sheet. Test the no-save branch too. | Tag `demo-ok-1` |
| **Sat 18:00** | **Evaluate the fix.** Same cases, paired comparison. | Two dataset runs compared |
| **Sat 19:00** | **M3 stretch:** Marble's invoice desk in Chrome, discovered with no code change. | Recording |
| **Sat 20:00** | **Feature freeze.** Bugs, polish, `LLM_CACHE=on` rehearsal, backup recording, README, Langfuse video, pitch deck. | `DEMO.md` checklist |
| **Sat 23:30** | **Submit.** | |

## 10. Demo script (draft for T0005)

1. **Discover.** Empty skill library, watching on. Browse a few profiles: the pet stays quiet. In Excel copy a lead name, search it in Chrome, open Message, send a greeting. Repeat for a second lead.
2. At the break the pet explains the steps it saw and the columns it will use. **Do all 8**, review the first draft, approve. A separate rehearsal checks that **Not now** causes zero sends and no save prompt.
3. The pet pauses on the two Jan Weber profiles; pick one. Show verified outcomes and the rows marked in Excel, then **Save as skill**. Rehearse **Just this once** separately and verify a restart shows no saved routine.
4. **Recall.** Open a fresh sheet of five different leads with the columns in another order. Start the first message by hand. After three steps the pet offers the saved routine for the other four. Approve, verify only those four recipients, final report, no save prompt.
5. (Stretch) Same pet, Marble's invoice desk: two follow-ups by hand, the pet offers the rest and asks at the branch "reminder or schedule?".

## 11. Cut list (in this order if we are late)

1. Vision fallback: adapters and AX only.
2. Skills drawer and manual "Run again". Keep automatic recall.
3. Excel enricher: fall back to clipboard + window title (entity = the copied value instead of the row).
4. Chrome network evidence for outcomes: keep UI-change evidence.
5. Batch size, keeping one ambiguous profile.
6. As a disclosed fallback, replay recorded discovery observations. Still show approval, execution, optional saving and recall on fresh data.

## 12. Stretch (only after M2)
Marble invoice desk (M3); more app classes in the bundle table (Mail, Slack); recurring time-based offers; after-review from per-record screenshots; time-saved dashboard.

## 13. Open questions for the team
- Owners for T0007–T0010. With 3 people, T0007 also takes the executor and T0010 keeps only `demo/`.
- Python for sensor and executor instead of Electron/TS (§16 D1): agreement from whoever owns T0007/T0010.
- Use case: LinkedIn-style cold outreach may read as spam tooling to a jury. Alternative with the same pipeline: Marble's invoice follow-up as the main story (§16 D10).
- Upload channel for Marble video, code + README, pitch deck and the separate Langfuse recording.

## 14. Langfuse challenge — does the pet know when to help?

The judges look for fit to the product and evidence of real improvement. Our test is whether the pet interrupts less during unrelated work while still recognizing genuine opportunities, and whether it finds the right task boundaries in noisy real activity.

### Instrument the decision, including silence
- One trace per `decide()` call: root `pet-suggestion`, children `segment-tasks` (code), `label-steps` (LLM), `detect-pattern` (alignment and recall match, code), `gate` (code). Quiet decisions are traced too, with the reason. Draft and explain traces link by session, suggestion ID and run ID. Session = watch period.
- T0009 reports the visible outcome and the user's choice through `pet:choice` → `/feedback` scores (T0011 names unchanged).
- T0010 supplies verified outcomes per record. Never infer success from a click.
- A missing trace is counted as missing telemetry, never as intentional silence. Evidence runs with `LLM_CACHE` off.

### Cases
Recorded and generated `Observation` streams with a specified skill store. Each case: stable ID, expected decision at each break (`quiet`, `discover`, `recall`), earliest allowed offer, expected skill ID, expected instance boundaries, scripted response, expected final state. Generate variants from three real recordings in code (insert browsing noise, reorder columns, abandon a draft, duplicate names, switch apps mid-task) instead of hand-writing 50.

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

Marble's two invoice rollouts carry a ground-truth `node_id` per event; converted to observations they measure step labeling against labels we did not write.

### Score behavior and prove improvement
1. Replay identical cases as a Langfuse dataset experiment against the baseline and the revised `decide()`. **False interruption rate** = offers at quiet checkpoints / quiet checkpoints. **Opportunity recall** = correct offers / expected opportunities, discovery and recall reported separately. **Segmentation F1** on instance boundaries. Raw counts; empty denominators shown as unavailable.
2. Keep T0011's scores. Add code checks for premature action, missing clarification, duplicate sends and unauthorized skill writes. Any consent violation blocks release.
3. `gpt-6-luna` judge through `ai/llm.py` for "which inferred steps lack support" and "does the summary overstate success"; check five judgments against human labels first. Judges stay out of the live path.
4. Find a real failure in a trace, change one thing, rerun, publish paired counts, regressions and trace links. Report actual results even if the change does not help. The 60-second video tells this one story; agree it with T0011.

---

## 15. App-independent task detection

The core idea: **follow the data, not the clock.** Two runs of the same task look alike because their values come from the same kind of record and flow through the same kinds of controls, not because the clicks have the same coordinates or timing. Everything from L1 up sees only app-independent fields; app adapters only make those fields more precise.

### 15.1 Signals we track

| # | Signal | Universal source (any app) | Enricher (if available) | Used for | MVP |
|---|---|---|---|---|---|
| S1 | Frontmost app, window title | NSWorkspace + AX `AXTitle` | URL (CDP), workbook (AppleScript) | Context, app class, leaving the task | need |
| S2 | Click + element | Event tap + AX element at point: role, label, parent chain | DOM role, accessible name, selector | Actions, target descriptors for replay | need |
| S3 | Committed text | AX `AXValue` of the field on blur / Enter | DOM input value | Value provenance, generated slots | need |
| S4 | Command keys | Event tap: Cmd+C/V/S/Z, Enter, Tab, Esc | – | Copy/paste/submit/save, undo signals failure | need |
| S5 | Clipboard copy | NSPasteboard `changeCount` + text | Source cell (Excel), source element (DOM) | Provenance: the strongest cross-app link | need |
| S6 | Selection | AX selected text | Excel: sheet, address, value, header | Entity anchor (record) | need (Excel) |
| S7 | Navigation / open | Window title change | URL change (CDP), file open | Step boundaries, domain | need |
| S8 | Outcome | Heuristic §15.5 from S2+S1+AX changes | Network POST 2xx, file mtime | Task end, verified success | need |
| S9 | Idle / typing | `CGEventSourceSecondsSinceLastEventType`, recent key events | – | Break detection, gate | need |
| S10 | Modal open | AX role `AXSheet`/`AXDialog` in focused window | DOM `[role=dialog]` | Gate: never interrupt a dialog | need |
| S11 | Agent vs human | Event source tag / agent-owned interval | CDP input never hits the tap | Exclude agent actions, detect takeover | need |
| S12 | Undo / delete after action | Cmd+Z, clearing a field | – | Mark the previous step unreliable | nice |
| S13 | Screenshot crop at click | Screen capture | – | Vision label when AX has no name | nice (cut) |
| S14 | File events | FSEvents in the working folder | – | Outcome for save/export tasks | nice |

What we deliberately do **not** track: raw keystrokes, mouse movement, screenshots while watching, non-allowlisted apps beyond their class.

### 15.2 L1 Normalize: observations → semantic actions (code)
- **Merge:** keystrokes into one `type` per field commit; click + focus on the same element into one action; the CDP and AX versions of one click into one.
- **Canonical target key:** `role:normalized_label` (lowercase, digits → `#`, record values replaced by `{v}`), plus `app_class` and `domain`. "Message Anna" and "Message Tom" both become `button:message {v}`. No coordinates, no selectors in the key.
- **Value index and provenance:** every value seen at a source (a copied cell, a selected cell, copied text) enters an index with its origin (`Leads!row=5,header=Name`). Every later value (typed, pasted, a clicked label, a window title) is matched against the index with a fixed list of transforms: identity, first token, last token, case fold, containment. A match makes the action's value a `binding` and links it to that record. Matching uses normalized text (NFC, case fold, whitespace) and the hash for truncated text.
- **Agent actions** are dropped here.

### 15.3 L2 Segment: actions → task instances (code)
- **Entity:** the record a value came from. Spreadsheet enricher: `(book, sheet, row)`. Without it: the copied value itself, or an ID-like token from a title or label (`[A-Z]{2,5}-\d+`, emails).
- **An instance** starts with the first action linked to a new entity. Unlinked actions between two linked actions of the same entity join it ("glue"). After the last linked action, glue continues until an outcome, the next entity starts, or 60 s pass.
- **It ends** with an outcome (`completed`), or without one when the user moves to another entity, goes idle for 90 s or turns watching off (`abandoned`).
- **Background:** actions linked to no entity and not glued stay outside every instance. Browsing and repeated searches of free text therefore never form a task.
- **Interleaving:** actions are assigned by link, so two records worked in parallel form two instances. Unlinked glue between them goes to the most recently linked entity.

### 15.4 L3 Label and L4 decide
- **L3 label (LLM, constrained):** one `ask_json` call per completed instance maps each action to a step label. The prompt gets the existing vocabulary (labels of saved skills and earlier instances) and must reuse a label when one fits; it may add a new one. Labels make the SOP readable and let two apps doing the same thing match ("Search person" on two different sites). Matching still prefers target keys (§15.4 alignment) and uses labels as a fallback.
- **Alignment (discovery, code):** align the two instances' action sequences with edit distance on `(verb, app_class, domain, target_key)`, falling back to the step label. Then per aligned position:
  - same slot type and same bound column → **binding**;
  - same literal value in both → **constant**;
  - different values, not bound → **generated** (the message): the LLM infers a template from both examples and the bound fields, shown for approval;
  - action in one instance only → **optional**;
  - different actions at the same position after a shared prefix → **branch**: the executor asks there.
- **Confidence (code, not LLM):** `aligned_fraction × binding_coverage × outcome_factor`, where `binding_coverage` is the share of value-carrying steps explained by bindings or constants and `outcome_factor` is 1 for two verified outcomes, 0.8 for one, 0 for none. Threshold 0.75.
- **Discovery requires:** two completed instances, distinct entities from the same source, at least one binding step, confidence ≥0.75, remaining eligible entities.
- **Recall:** prefix-align the open instance with each saved skill's trigger. Match on `required_columns` by header name (reordered columns still match). Offer when k=3 steps align and one of them is a binding step. Two skills match → quiet.
- **Remaining entities:** rows of the same sheet with the required columns filled, not in a completed instance of this session, not the open one, not marked done in a status column if one exists.

### 15.5 Outcome detector (shared by sensor and executor)
A step counts as completed only with evidence after an action whose label matches `send|submit|save|create|schedule|post|confirm|done` (configurable):
1. Strong: a network POST with 2xx (CDP), a saved file mtime change, or a cell write in the source sheet.
2. Medium: within 3 s the dialog closed, the field was cleared, the URL changed, or a toast or status text appeared matching `sent|saved|success|scheduled`.
3. None: no completion. The instance stays open or is abandoned.
The executor uses the same function, so "the agent says it sent" and "the user sent" are judged identically.

### 15.6 Executor: app-independent replay
Each step stores a target descriptor (role, label pattern, app class, domain) plus optional replay hints. Resolution order, first that works:
1. **App adapter:** Chrome via Playwright on the CDP connection (`get_by_role(role, name=...)`), Excel via AppleScript (read the row, write a status cell).
2. **Accessibility:** find the element by role and label in the frontmost window, `AXPress` or set `AXValue`.
3. **Vision:** screenshot + computer-use model with the step label as instruction. Only in an approved run; always verified with §15.5.

Two matching targets → pause and ask, never pick one. **Agent vs human:** CDP input never reaches the OS event tap. Synthetic OS events carry a marker in `kCGEventSourceUserData`. During a run, any untagged mouse or key event is a human takeover and stops the run after the current step.

---

## 16. Design rationale for review

For the reviewing agent: each decision lists why, what we rejected, what would prove it wrong and a question to attack. Please also challenge the ordering of milestones and what is cut first.

**D1. Python sensor and executor; Electron only for the pet.**
Why: capture of real apps uses OS APIs (Accessibility, event tap, pasteboard) that PyObjC reaches directly; Playwright, xlwings and Marble's Cua starter are Python; the brain is already Python, so schemas are not mirrored in TypeScript. Rejected: Electron main with native Node modules (`uiohook-napi` plus a Swift helper for AX): two languages for one data path. Wrong if: PyObjC event tap or AX calls are too slow or unstable (AX at point should take < 20 ms). Question: is a Python process with Input Monitoring and Accessibility permissions reliable enough to demo, given macOS grants them to the launching terminal or binary?

**D2. Universal signals first, enrichers optional.**
Why: app independence is only real if the pipeline works with `--no-enrich`; enrichers add precision for the two demo apps. Rejected: per-app integrations only (not independent) and screenshots + vision only (slow, expensive, privacy-heavy, hard to evaluate). Wrong if: AX labels in Chrome or Excel are too poor to tell controls apart. Question: does Chrome expose its web AX tree to a non-assistive client without `AXManualAccessibility`, and does Excel's grid expose cells via AX? Both are unverified.

**D3. Value provenance as the backbone.**
Why: what makes two runs the "same task" in knowledge work is that the same kind of data flows from a record into the same kind of fields. It gives segmentation (entity), generalization (binding vs constant vs generated) and noise rejection (unlinked actions) from one mechanism, all deterministic. Rejected: n-grams over raw events (breaks on any extra click), time windows (break on interruptions), asking an LLM to segment a log (unreplayable, uncalibrated). Wrong if: users type values from memory or the record value is transformed beyond the fixed transform list (e.g. "Dr. Anna Müller" → "Anna"). Question: which common workflows have no copy, selection or visible shared value at all, and what anchor would work there?

**D4. Entity = source record.**
Why: rows are the natural unit of "do the rest"; remaining work is computable. Rejected: entity = free-text value only (no notion of "the remaining 8"). Wrong if: the source is not tabular (an inbox, a ticket list). Question: is a list view in a browser (rows with an ID token) enough as a generic source for M3?

**D5. Glue rules and timeouts (60 s glue, 90 s abandon).**
Why: actions like "click Message" carry no value but belong to the task. Rejected: glue by app (breaks when the task spans apps). Wrong if: long reading pauses inside a task exceed the timeouts, or unrelated clicks between two linked actions get glued in. Question: should glue instead require the same window or tab as the previous linked action?

**D6. Target key = role + normalized label, no coordinates or selectors.**
Why: survives layout changes, other screen sizes, reordered rows and other sites with the same semantics. Rejected: CSS selectors (site-specific), coordinates (fragile). Wrong if: two controls share role and label ("Send" in two panes). Question: is adding the nearest landmark or heading to the key worth the complexity?

**D7. LLM only labels and writes; code decides.**
Why: deterministic `decide()` is replayable, testable on the Langfuse dataset and cheap; the only LLM call in the decision path is constrained labeling per completed instance. Confidence is computed, which fixes the earlier gap that an LLM-reported confidence was uncalibrated. Rejected: LLM judges "is this a repeated task?" (expensive, non-deterministic, hard to explain). Wrong if: target keys rarely match across instances, so alignment depends mostly on LLM labels, which reintroduces non-determinism. Question: should labeling be cached per target key so the same action always gets the same label?

**D8. Discovery needs two verified outcomes; recall needs three aligned steps.**
Why: two examples is the minimum to separate constants from variables; outcomes stop abandoned drafts from becoming routines; recall can be earlier because the user already approved the routine. Rejected: one example plus LLM guess (cannot tell constant from variable). Wrong if: k=3 is too late in short workflows or too early when skills share a prefix. Question: should k depend on the skill length or on how distinctive the prefix is among saved skills?

**D9. One outcome detector for humans and the agent.**
Why: the strongest failure the Langfuse judge cares about is a false success claim; using the same evidence rule for both makes the report honest by construction. Wrong if: medium evidence (dialog closed) fires on cancel. Question: should a dialog closed after a click on a `cancel|close` control count as negative evidence?

**D10. Demo use case stays lead outreach, Marble invoice desk as stretch proof.**
Why: outreach shows cross-app provenance (Excel → Chrome) and a generated message, the two hardest parts. Risk: reads as spam tooling; LinkedIn forbids automation, so we use our own mock site. Alternative: lead with Marble's invoice follow-up (their data, their branch question). Question: which story scores higher on Marble's "fit into someone's day"?

**D11. Privacy by allowlist and committed values.**
Why: system-wide capture is the main trust cost of leaving the sandbox; allowlist + no keystrokes + no screenshots while watching keeps the claim simple and true. Wrong if: the allowlist hides the context switch that should stop an offer. Question: is the anonymous `focus` event for other apps enough for the gate?

**Known weak spots we have not solved:**
- Values typed from memory or transformed beyond the transform list break provenance (D3).
- Non-tabular sources have no "remaining work" list (D4).
- Two identical controls in one window (D6).
- macOS permission prompts can break a live demo: grant them before the demo and keep a recording.
- Time: the sensor alone is about half a day for one person. M0 at Fri 23:30 is tight with nobody assigned to T0007 yet.

**Assumptions to verify first (each < 15 min):**
1. Chrome started with `--remote-debugging-port` and a separate profile accepts `connect_over_cdp` and `add_init_script`.
2. AX element at point returns a useful role and label for a button inside a Chrome page and for an Excel cell.
3. AppleScript returns sheet, address, value and the row-1 header of Excel's selection in < 200 ms.
4. A Quartz listen-only event tap from Python receives clicks once Input Monitoring is granted.
5. Events posted with a `kCGEventSourceUserData` marker can be told apart in the tap.
