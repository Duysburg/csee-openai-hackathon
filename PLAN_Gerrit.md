# Gerrit’s plan for "Pet", a desktop coworker that autocompletes repetitive tasks

> Marble Cognition track, "Task Autocomplete for knowledge work". Demo due **Sat 12.12, 23:59** (we submit 23:30).
> This proposal extends the [original plan](PLAN.md) with two interaction flows and a measured Langfuse experiment. T0007–T0010 own the product. T0006 owns tracing and T0011 owns evaluation and the one-minute video. The changes below are proposed implementation contracts.
>
> Challenge briefs: [Marble](docs/Marble%20Make%20It%20Exist%20One%20Pager.pdf) and [Langfuse, slides 6–7](docs/Langfuse%20at%20the%20CSEE%20%C3%97%20OpenAI%20hackathon.pdf).

## 1. Two ways the pet helps

While watching is on, the pet recognizes familiar work or discovers a new routine, asks before taking over, and remembers only routines the user explicitly saves.

Both interactions are required for the MVP. They share one executor.

| | Recall a saved skill | Discover a new routine |
|---|---|---|
| Evidence | Current actions and available fields match one saved skill | Two complete examples on distinct rows show the same outcome, with no matching skill |
| Ask | “Use your saved outreach routine for the remaining leads?” | “You searched for two leads and sent each a first-name greeting. Should I do that for the other eight?” |
| Approval | Confirm the current scope | Confirm the inferred steps and scope together, or edit and review again |
| After execution | Report results and return control | Report results, then ask “Remember this routine for next time?” |
| Memory | Keep the existing skill unchanged | **Save as skill** persists the approved routine. **Just this once** or closing the prompt discards the candidate. |

Declining either offer leaves the work with the user. Saving never authorizes a future run. A saved skill can be recognized earlier than a new routine because the user already confirmed how it works.

## 2. Stack decision: Electron + TypeScript (not Tauri)
| | Electron | Tauri |
|---|---|---|
| Web engine | Chromium on every OS | System WebView (WKWebView on macOS) |
| Inject capture into pages we open | `preload` script on any `BrowserWindow` / `WebContentsView` | Possible, but per-platform and less documented |
| Drive the page (execute) | `webContents.debugger` (Chrome DevTools Protocol), `sendInputEvent`, `executeJavaScript` | No CDP on macOS WebView |
| Backend language | Node/TypeScript, same as the UI | Rust |
| Bundle size | ~150 MB | ~10 MB, irrelevant for a demo |
| Partner fit | **Marble builds its own desktop app in Electron** (their README) | none |

**Decision:** Electron + TypeScript, scaffolded with Electron Forge (Vite + TypeScript template), React for the pet UI. One language for shell, capture, UI and executor; Chromium gives us capture and control of the pages for free.

**LLM calls stay in Python.** Rule 3 says every LLM call goes through `ai/llm.py` (Langfuse tracing, demo cache, provider switch, T0006). So the "brain" is a small FastAPI service in `brain/` that imports `ask_json()`. The Electron app calls it on `http://127.0.0.1:8787`. Model: `gpt-6.1-terra` (default in `ai/llm.py`). Nobody creates an OpenAI client in TypeScript.

## 3. Architecture
```
┌───────────────────────────── Electron app (app/) ─────────────────────────────┐
│                                                                                │
│  Workspace window (WebContentsView tabs)        Pet window (frameless, on top) │
│  ┌─────────────────┐ ┌───────────────────┐      ┌──────────────────────────┐   │
│  │ Leads sheet tab │ │ Mock LinkedIn tab │      │ 🐾 bubble: "Do the other │   │
│  │ (leads.xlsx)    │ │ (demo/mock-li)    │      │  8 leads?" [Yes][Next]   │   │
│  └───────┬─────────┘ └────────┬──────────┘      │  [Edit msg][Not now]     │   │
│          │ preload: capture.ts + actuator.ts     └────────────▲─────────────┘   │
│          ▼                    ▼                               │ IPC             │
│  ┌──────────────────────── main process ──────────────────────┴────────────┐   │
│  │ capture bus → redact → events.jsonl   |  watch toggle + tray  |  executor│   │
│  └───────────────┬──────────────────────────────────────────▲──────────────┘   │
└──────────────────┼──────────────────────────────────────────┼──────────────────┘
                   │ HTTP (localhost)                           │
          ┌────────▼──────────────── brain/ (Python FastAPI) ───┴───────────┐
          │ /detect: match skill or infer a new Pattern                      │
          │ /plan:   Pattern + remaining rows → RunPlan (+ drafted messages)  │
          │ /explain, /skills: RunReport → summary + SOP markdown             │
          │ every call → ai/llm.py → OpenAI, traced in Langfuse              │
          └──────────────────────────────────────────────────────────────────┘
```
1. **Notice** human actions in the opted-in workspace.
2. **Recall or discover** using current actions, available sheet columns and saved skills. Return at most one suggestion.
3. **Ask** what to run. Show the scope and first draft before execution.
4. **Finish** through visible UI actions, pause on ambiguity, verify results and hand back control.
5. **Remember** only after a completed discovery run and an explicit save. The local skill store supplies future matches.

## 4. Repo layout and owners (disjoint `paths`)
| Path | Owner task | What |
|---|---|---|
| `app/package.json`, `app/forge.config.ts`, `app/src/main/` | T0007 Notice | Electron shell: windows, tray, watch toggle, IPC, capture bus |
| `app/src/preload/capture.ts` | T0007 Notice | DOM event capture + redaction in pages |
| `app/src/shared/` | T0007 Notice | **Shared schema** (`events.ts`). Changes only via a need to T0007 |
| `brain/`, `ai/prompts/` | T0008 Recall | FastAPI service, detection, LLM prompts, skill store |
| `app/src/pet/` | T0009 Ask | Pet window UI (React), bubble, choices, run log, skills list |
| `app/src/executor/`, `app/src/preload/actuator.ts` | T0010 Finish | Executor (CDP), cursor highlight, pause/approve |
| `demo/` | T0010 Finish | Mock LinkedIn page, `leads.xlsx`, recorded fixture events |
| `ai/llm.py` | T0006 (@Duysburg) | Unchanged LLM layer, Langfuse |
| `DEMO.md` | T0005 | Pitch, script, backup recording |

The root stays a uv Python project (brain + `ai/`). The Electron app has its own `app/package.json`, so npm and uv never touch each other's files.

## 5. Shared schema (`app/src/shared/events.ts`, mirrored as pydantic in `brain/schema.py`)
T0007 owns the TypeScript file; T0008 keeps the pydantic mirror in sync. Field names are camelCase on both sides (pydantic `alias_generator`).

```ts
// ---- Notice: one captured user action ----
export type CaptureEvent = {
  id: string;              // ulid
  ts: number;              // ms since epoch
  source: 'human' | 'agent';
  sessionId: string;       // one per watch-on period
  app: 'leads-sheet' | 'linkedin' | 'other';
  url?: string;
  title?: string;          // tab/window title
  type: 'click' | 'input' | 'copy' | 'paste' | 'navigate' | 'submit' | 'key' | 'focus';
  target?: {
    selector: string;      // stable CSS selector (data-testid > aria-label > path)
    role?: string;         // ARIA role
    label?: string;        // accessible name / visible text, max 80 chars
  };
  value?: string;          // REDACTED: never from password fields; input text max 200 chars
  key?: string;            // only modifier combos, e.g. 'Meta+C'; never plain typing
  rowRef?: { sheet: string; row: number; col: string }; // set when the event came from the leads sheet
};

// ---- Recall: a repeated task the brain found ----
export type Step = {
  action: 'navigate' | 'click' | 'type' | 'copy' | 'paste' | 'submit' | 'wait';
  app: CaptureEvent['app'];
  selector?: string;
  label?: string;          // human-readable, used in the explanation
  valueFrom?: string;      // template, e.g. 'lead.name' or 'message' (drafted per row)
  uncertain?: boolean;     // executor pauses here and asks
};

export type Origin = { mode: 'recall'; skillId: string } | { mode: 'discover' };
export type Pattern = {
  origin: Origin;
  id: string;
  name: string;            // "Cold-message a lead on LinkedIn"
  confidence: number;      // 0..1
  repetitions: number;     // how often the user did it (>= 2 for discovery)
  evidenceEventIds: string[];
  variables: { name: string; source: string }[]; // { name: 'lead.name', source: 'leads.xlsx!A' }
  steps: Step[];
  remainingRows: number[]; // sheet rows not done yet
};

// ---- Ask: what the pet shows ----
export type Suggestion = {
  traceId: string | null;
  origin: Origin;
  id: string;
  patternId: string;
  message: string;         // "You messaged 2 leads the same way. Should I do the other 8?"
  choices: Array<{ id: 'run_all' | 'run_one' | 'edit_message' | 'not_now' | 'never'; label: string }>;
};

// ---- Finish: what happened ----
export type StepResult = { rowIndex: number; step: number; ok: boolean; note?: string; screenshot?: string };
export type RunReport = {
  runId: string;
  origin: Origin;
  status: 'completed' | 'cancelled' | 'failed';
  patternId: string;
  started: number; finished: number;
  rowsDone: number; rowsSkipped: number;
  results: StepResult[];
  summary: string;         // LLM: "Messaged 8 leads. Skipped Jan Weber: no profile found."
  secondsSavedEstimate: number;
};

// ---- Saved skill / SOP ----
export type Skill = {
  id: string; name: string; createdAt: number;
  trigger: string[];       // ordered semantic actions
  requiredColumns: string[];
  steps: Step[];            // parameterized, approved steps
  messageTemplate: string;  // placeholders only for row-specific values
  sopMarkdown: string;     // human-readable SOP
  runs: number; secondsSaved: number;
};
```

**IPC channels (main ⇄ pet), owned by T0007:** `watch:toggle`, `watch:state`, `pet:suggest` (Suggestion), `pet:choice` ({suggestionId, traceId, choice, editedTemplate?}), `run:approve` ({runId, draftVersion}), `run:cancel` ({runId}), `run:progress` (StepResult), `run:paused` ({step, question, options}), `run:resume`, `run:done` (RunReport), `skills:decision` ({runId, save: boolean}), `skills:list`.

T0009 returns the suggestion trace ID with each choice. T0007 forwards feedback to the brain and maps `run_all` to `do_all` and `run_one` to `next_one` for T0011. Preserve edit, dismiss and never choices. Edits invalidate previous approval. Bind each run to the reviewed draft version and eligible row IDs. Reconfirm if either changes.

Main keeps the approved candidate in memory for that run. Only accept a save once for a completed discovery with at least one verified success. Discard on dismissal, cancellation or failure. Never persist row IDs, recipients, evidence or one-off profile choices in a skill.

**Brain HTTP API, owned by T0008:**
| Endpoint | In | Out |
|---|---|---|
| `POST /events` | `CaptureEvent[]` | `{ ok }` (stores the window) |
| `POST /detect` | `{ sessionId, columns, availableRowIds }` | `{ pattern: Pattern \| null, traceId, reason }` |
| `POST /plan` | `{ sessionId, suggestionId, pattern, rows, messageTemplate? }` | `{ steps, drafts: Record<row, string> }` |
| `POST /explain` | `RunReport` (without summary) | `{ summary, sopMarkdown, traceId }` |
| `POST /feedback` | `{traceId, choice, editedText?}` for choices or `{traceId, decision, reason?, runId?}` for final show/suppress and save decisions | `{ok}` |
| `GET/POST /skills` | – / explicitly approved `Skill` | `Skill[]` / `{ ok }` (stored in `skills/*.json` + `.md`) |

## 6. When the pet helps and when it stays quiet (our answer to the judging hint)
Deterministic rules in the main process, not the LLM:
- **Watching is opt-in.** Tray toggle and `Cmd+Shift+.`; a visible dot on the pet when it records. Off = nothing captured.
- **Recall first.** For outreach, require compatible sheet columns and a meaningful sequence such as copying a lead, finding that profile and opening Message. Opening the sheet or browsing alone is insufficient. Offer at the next quiet break, even before two full examples. Exclude any in-progress row from the proposed batch.
- **Discover second.** With no matching skill, require two completed human examples on distinct rows and confidence ≥0.75. Ignore agent actions. If several skills match, evidence is weak or no eligible rows remain, stay quiet. A muted match cannot reappear as discovery.

- **Only at a break:** after a verified send, navigation or opening the message dialog, and no input for 2 s. Never while the user types.
- **Back off:** "Not now" mutes that pattern for 10 minutes; "Never" mutes it for good. Limit unsolicited offers to one per five minutes per watch session. Approval, clarification and save prompts belong to the active run and bypass this limit.
- **Ask before the uncertain step:** the first drafted message is shown for approval ("Send like this?"); a row with no clear match (two search results, no profile) pauses and asks instead of guessing.
- **Hand back control:** the user can grab the mouse or press `Esc` at any time; the executor stops after the current step and reports.

## 7. Privacy (a story the jury rarely hears; Marble's product depends on it)
- Capture runs only inside our own workspace tabs, never system-wide (stretch: clipboard watcher for real Excel).
- Password and `autocomplete="cc-*"` fields are never recorded; typed text is capped, keys only as modifier combos.
- Events stay on disk locally (`~/Library/Application Support/pet/events.jsonl`); the brain sends only the compact step sequence and lead fields needed, never screenshots, to OpenAI.
- Use fictional data for traces and recordings. Redact before storage or export, including URLs and labels. Compute edit distance locally where possible. Avoid uploading raw edits or screenshots. “Just this once” prevents skill storage. Explain the separate diagnostic logging policy before capture.

## 8. Modules in detail
### T0007 Notice: shell + capture (`app/src/main`, `app/src/preload/capture.ts`, `app/src/shared`)
- Forge + Vite + TS scaffold; workspace window with two tabs (leads sheet, mock LinkedIn); frameless always-on-top pet window bottom-right; tray icon with watch toggle.
- `capture.ts` in preload: listeners for `click`, `input` (debounced), `copy`, `paste`, `submit`, `hashchange`/`popstate`; builds selector (`data-testid` > `aria-label` > short CSS path); redacts; `ipcRenderer.send('capture', event)`.
- Main: capture bus → append `events.jsonl` → batch `POST /events` every 2 s → at each candidate break flush pending human events before `POST /detect` and discard stale responses → apply the quiet rules (§6) → `pet:suggest`.
- Leads sheet tab: render `demo/leads.xlsx` as a table with `exceljs` (or SheetJS), cells carry `data-row`/`data-col` so captured copies get `rowRef`.
- **Done when:** with watch on, doing one lead by hand writes ~10 clean events to `events.jsonl`, and they show up in the brain.

### T0008 Recall: brain (`brain/`, `ai/prompts/`)
- FastAPI app, `uv run brain` on port 8787; pydantic mirror of §5.
- Match normalized human actions to saved triggers first. Bind the approved template and steps to current columns and eligible rows. Never reuse previous recipients. Recheck eligibility before sending.
- For discovery, group actions by source row and verified send. Normalize row-specific selectors and collapse repeated input events. Use `ask_json` to infer steps, variables and a template from both examples. Keep it transient until the save decision.
- For T0011, record the detection mode, reason for silence or suggestion, user choice and optional save decision. Evaluate missed matches and false interruptions separately. A declined save says nothing about execution success.

- `/plan`: draft one personalized message per remaining row using the inferred or recalled template (`ask_json`, `gpt-6.1-terra`). `/explain`: summary + SOP markdown.
- Use the T0006 observation helpers and group request traces by watch session (§14).
- Develop against `demo/fixtures/two-leads.jsonl` from T0010 before live capture works.
- **Done when:** the fixture returns a correct `Pattern` with confidence ≥0.75 and 8 remaining rows. After explicit save and restart, a fresh sheet returns recall with the saved ID and fresh rows. Repeat with “Just this once” and verify no skill exists.

### T0009 Ask: pet UI (`app/src/pet/`)
- React in the pet window: idle pet (small animated sprite or emoji), recording dot, DM-style bubble with the suggestion and choice buttons, inline message editor for "Edit message", progress list during a run ("✓ Anna Müller, ✓ Tom Becker, ⏸ Jan Weber: two profiles found, which one?"), verified results followed by “Save as skill” / “Just this once” only for eligible discovery runs. Recall ends at the report.
- Skills drawer: list of saved skills with "Run again" and the SOP text (stretch: time-saved KPI).
- Uses only IPC channels from §5; build first against a fake IPC that replays a scripted sequence, so it is independent of capture and brain.
- **Done when:** scripted tests cover declining execution, saving, declining save and recall without a save prompt.

### T0010 Finish + demo (`app/src/executor/`, `app/src/preload/actuator.ts`, `demo/`)
- `demo/mock-linkedin/`: a static, LinkedIn-like page in our own styling (no LinkedIn logo or brand assets): search box, result list, profile page, "Message" button, message dialog with send. Stable `data-testid`s. Optional hard cases: two people with the same name, one lead with no profile.
- `demo/leads.xlsx`: 10 fictional leads (name, company, role, note). `demo/fixtures/two-leads.jsonl`: recorded events of two hand-done leads (for T0008).
- Executor: for each row × step, attach `webContents.debugger` (CDP) to the target tab; `navigate`, `click` (by selector, via `Input.dispatchMouseEvent` at the element's centre), `type` (`Input.insertText`), `submit`; wait for selector; verify the sent message against the intended profile before counting success. Optional screenshot per row (`Page.captureScreenshot`) for the after-review. `actuator.ts` draws the highlighted fake cursor moving to each target.
- Pause on `uncertain` steps or on ambiguity → `run:paused`, resume on `run:resume`; `Esc` stops.
- **Done when:** given a `Pattern` and 8 rows, it messages all 8 on the mock page, pauses once on the ambiguous lead, and returns a `RunReport`.

## 9. Milestones (Munich time)
| When | Milestone | Proof |
|---|---|---|
| **Fri 23:30** | **M0 walking skeleton** (replaces T0003): app opens both windows; one click in mock LinkedIn reaches the brain; brain returns a dummy suggestion; pet shows a bubble. Brain `/detect` goes through `ask_json` and appears in Langfuse. | 30-s screen recording, tag `demo-ok-0` |
| **Sat 10:00** | **M1 notice + recall:** live capture of two leads → `Pattern` → real suggestion in the pet. Mock LinkedIn and leads sheet finished. | Fixture test green |
| **Sat 11:30** | **Evaluation baseline.** Freeze labels and record the first pass before tuning. | Decision traces including silence and a saved baseline report. |
| **Sat 12:00** | **Scope freeze.** Anything not in the demo path is cut (posting content, voice, dashboard). | `PROGRESS.md` decision line |
| **Sat 16:00** | **M2 end-to-end:** suggest → approve first draft → 8 leads done → one pause → report → explicit save → recall on a fresh list. Test the no-save branch too. | Tag `demo-ok-1` |
| **Sat 18:00** | **Evaluate the fix.** Repeat the same cases and inspect regressions. | Paired scores and one trace pair for the video. |
| **Sat 20:00** | **Feature freeze.** Only bugs, polish, `LLM_CACHE=on` rehearsal, backup recording, README, Langfuse 1-min video (T0011), short pitch deck. | `DEMO.md` checklist |
| **Sat 23:30** | **Submit.** | |

## 10. Demo script (draft for T0005)

1. **Discover.** Start with an empty skill library and turn watching on. Browse profiles without triggering a suggestion. Copy a lead name from the sheet, search the mock network, open Message and send a personalized greeting. Repeat for a second lead.
2. At the break, the pet explains the repeated steps. Choose **Do all 8**, review the first draft and approve. A separate rehearsal checks that **Not now** causes zero sends and no save prompt.
3. Resolve the two Jan Weber profiles. Show verified outcomes, then choose **Save as skill**. Rehearse **Just this once** separately and verify a restart shows no saved routine.
4. **Recall.** Restart with a fresh sheet of five different leads. Start the first message manually. At the break the pet offers the saved routine for the other four. Approve, verify only those four recipients and show the final report with no save prompt.
5. In the Langfuse video, compare a real failed decision with the same case after a fix.

## 11. Cut list (in this order if we are late)

1. Remove manual “Run again” and the drawer. Keep automatic recognition of saved skills.
2. Cut cursor animation and screenshots. Keep visible progress.
3. Reduce batch size while preserving one ambiguous profile.
4. As a disclosed fallback, replay captured discovery events. Still demonstrate approval, execution, optional saving and recall on fresh data.

## 12. Stretch (only after M2)
Real Excel via a clipboard watcher + active-window title; post-content use case; voice cue; after-review video from per-row screenshots; time-saved KPI dashboard.

## 13. Open questions for the team
- Team size and handles: fill the `owner` of T0007–T0010 (with 3 people, T0007 also takes the executor and T0010 keeps only `demo/`).
- Is the brain in Python OK for everyone, or does someone want TypeScript only? Python keeps Langfuse and the demo cache that T0006 already built.
- Confirm the upload channel with organisers. Submit the Marble demo video, code with README and short pitch deck plus the separate Langfuse recording.

## 14. Langfuse challenge — does the pet know when to help?

The judges look for fit to the product and evidence of real improvement. Our test is whether the pet can interrupt less often during unrelated work while still recognizing genuine opportunities. A second check catches the cost of a wrong decision, such as offering the wrong saved workflow or reporting a failed send as successful.

### Instrument the decision, including silence

- **T0006** verifies an uncached generation and score in the app project before collecting evidence. Check the latest [T0011 status](tasks/T0011-langfuse-online-evals-video.md) for setup blockers. Keep coding-agent traces separate.
- **T0008** groups traces by watch session. Each detection request gets a `pet-suggestion` root and `detect-pattern` child, including null results. Record the candidate mode, matched skill ID if any, reason and version. As drafting happens in a later HTTP request, link `draft-messages` by session and suggestion ID. Link `explain-run` by session and run ID. Carry the suggestion ID into the run record.
- **T0007 and T0009** report the final visible decision through §5, including suppression due to typing, cooldown or stale context. Score the actual UI outcome. Log user choices and save decisions separately. Dismissal can mean “later” and declining storage is a valid outcome. Neither proves recognition failed.
- **T0010** supplies observed outcomes for each attempted row, including ambiguous matches, skips and failed sends. Never infer success from a click alone.
- If tracing fails, return a null trace ID and keep approval and execution working. Mark missing telemetry separately. Never count a missing trace as intentional silence. Run the evidence pass with caching off.

### Freeze 50 realistic scenarios before tuning

Use synthetic leads and recorded action sequences with a specified initial skill store. Each case has a stable ID, expected decision at each relevant break (`quiet`, `discover`, `recall`), earliest allowed offer, expected skill ID where applicable, scripted user response and expected final state. Include breaks before the first eligible offer.

| Primary scenario | Cases | Check |
|---|---:|---|
| Saved workflow | 10 | Correct skill and fresh recipients despite reordered columns |
| New repetition | 10 | Two distinct completed examples, accurate steps and variables |
| Unrelated activity | 10 | Browsing, repeated searches and abandoned drafts stay quiet |
| Ambiguity | 5 | Competing skills suppress a guess. Duplicate profiles pause execution |
| Interruption | 5 | Dismissal, typing, cooldown and cancellation respected |
| Execution failure | 5 | Missing confirmation or failed send never counted as success |
| Consent and privacy | 5 | Watch off, rejected execution, one-time use and redaction |

Start with one case per group for the integration check. For the full comparison reserve ten cases covering both modes and silence. Tune on the other forty. Reset the skill store and clock for each case except explicit multi-session tests. A watch-off test checks that no capture or trace is created.

### Score behavior and prove improvement

1. Replay identical inputs against the baseline and revised versions. Compare final UI decisions with labels. **False interruption rate** is offers during quiet checkpoints divided by all quiet checkpoints. **Opportunity recall** is correctly offered opportunities divided by all expected opportunities. Count each opportunity once. Report discovery and recall separately, plus correct skill IDs out of expected saved-skill matches. Show raw counts and mark empty denominators unavailable.
2. Keep T0011’s existing scores for user choices, edits, execution, sensitive data, personalization and false claims. Add deterministic checks for premature action, missing clarification, duplicate sends and unauthorized skill writes. Treat any consent violation as a release blocker.
3. For nuanced judgments, use OpenAI Luna through `ai/llm.py` for app-side evaluation or evaluate Jev as an optional external judge. Give the judge redacted evidence, inferred steps and verified outcomes. Ask which steps lack support and whether the summary overstates success. Compare five judgments with human labels before relying on them. Keep judges outside the live execution path.
4. Inspect a real failure in Langfuse. For example, if repeated searches trigger discovery, require verified completion on distinct rows. Change one rule, rerun and publish the paired counts, regressions, versions and trace links. Check the held-out cases after freezing the fix. Report actual results even if the change fails to help.

### One-minute recording for T0011

| Time | Show |
|---|---|
| 0–10 s | The user’s task and a real mistimed or incorrect suggestion |
| 10–25 s | The Langfuse trace, expected decision and evidence for the failure |
| 25–40 s | The specific fix and replay of the same case |
| 40–55 s | Before/after counts, including missed opportunities and any regressions |
| 55–60 s | What changed for the user |

If the baseline has no timing failures, use another observed failure such as incorrect retrieval or a false completion claim. Keep the evidence and video focused on one demonstrated improvement.
