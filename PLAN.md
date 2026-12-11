# PLAN: "Pet", a desktop coworker that autocompletes repetitive tasks

> Marble Cognition track, "Task Autocomplete for knowledge work". Demo due **Sat 12.12, 23:59** (we submit 23:30).
> This file is the build plan. Task ownership lives in `tasks/T0007`–`T0010`. Rules from `AGENTS.md` still apply.

## 1. What we build, in one sentence
A small desktop pet that watches what you do (only while switched on), notices when you repeat the same task, asks in a DM-style bubble whether it should take over, finishes the rest, tells you what it did, and saves the flow as a reusable skill (SOP).

**Demo use case:** a sales rep has a lead list in a spreadsheet. For each lead they copy the name, search it on LinkedIn, open the profile, click "Message", paste a cold message with the first name, send. After two leads by hand, the pet offers to do the other eight.

**Judging hint we design for:** "Show us how your agent knows when to help and when to stay quiet." The pet only speaks at a natural break, after two full repetitions, above a confidence threshold. Section 6 lists the rules.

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
          │ /detect: n-gram repetition (code) → ask_json → Pattern            │
          │ /plan:   Pattern + remaining rows → RunPlan (+ drafted messages)  │
          │ /explain, /skills: RunReport → summary + SOP markdown             │
          │ every call → ai/llm.py → OpenAI, traced in Langfuse              │
          └──────────────────────────────────────────────────────────────────┘
```
Four loops, matching the brief's verbs:
1. **Notice** (capture): preload scripts record clicks, inputs, copy/paste, navigation and form submits in the workspace tabs. Main process redacts, tags, appends to `events.jsonl`, and forwards to the brain.
2. **Recall** (patterns): the brain finds repeated action sequences in code, then the LLM names the task, finds its variables (`lead.name`, `lead.company`), and writes it as steps.
3. **Ask** (pet): the pet window shows a DM-style bubble with 3–4 choices at a quiet moment.
4. **Finish** (execute + explain): the executor replays the steps for the remaining rows through CDP, highlights the cursor, pauses on uncertain steps, then the pet explains what it did and saves the skill.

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

export type Pattern = {
  id: string;
  name: string;            // "Cold-message a lead on LinkedIn"
  confidence: number;      // 0..1
  repetitions: number;     // how often the user did it (>= 2 to suggest)
  evidenceEventIds: string[];
  variables: { name: string; source: string }[]; // { name: 'lead.name', source: 'leads.xlsx!A' }
  steps: Step[];
  remainingRows: number[]; // sheet rows not done yet
};

// ---- Ask: what the pet shows ----
export type Suggestion = {
  id: string;
  patternId: string;
  message: string;         // "You messaged 2 leads the same way. Should I do the other 8?"
  choices: Array<{ id: 'run_all' | 'run_one' | 'edit_message' | 'not_now' | 'never'; label: string }>;
};

// ---- Finish: what happened ----
export type StepResult = { rowIndex: number; step: number; ok: boolean; note?: string; screenshot?: string };
export type RunReport = {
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
  pattern: Pattern;        // replayable
  sopMarkdown: string;     // human-readable SOP
  runs: number; secondsSaved: number;
};
```

**IPC channels (main ⇄ pet), owned by T0007:** `watch:toggle`, `watch:state`, `pet:suggest` (Suggestion), `pet:choice` ({suggestionId, choice}), `run:progress` (StepResult), `run:paused` ({step, question, options}), `run:resume`, `run:done` (RunReport), `skills:list`.

**Brain HTTP API, owned by T0008:**
| Endpoint | In | Out |
|---|---|---|
| `POST /events` | `CaptureEvent[]` | `{ ok }` (stores the window) |
| `POST /detect` | `{ sessionId }` | `Pattern \| null` |
| `POST /plan` | `{ pattern, rows, messageTemplate? }` | `{ steps, drafts: Record<row, string> }` |
| `POST /explain` | `RunReport` (without summary) | `{ summary, sopMarkdown }` |
| `GET/POST /skills` | – / `Skill` | `Skill[]` / `{ ok }` (stored in `skills/*.json` + `.md`) |

## 6. When the pet helps and when it stays quiet (our answer to the judging hint)
Deterministic rules in the main process, not the LLM:
- **Watching is opt-in.** Tray toggle and `Cmd+Shift+.`; a visible dot on the pet when it records. Off = nothing captured.
- **Two full repetitions** before any suggestion (`pattern.repetitions >= 2`), and `confidence >= 0.75`.
- **Only at a break:** after a `submit` or `navigate`, and no input for 2 s. Never while the user types.
- **Back off:** "Not now" mutes that pattern for 10 minutes; "Never" mutes it for good. Max one bubble per 5 minutes.
- **Ask before the uncertain step:** the first drafted message is shown for approval ("Send like this?"); a row with no clear match (two search results, no profile) pauses and asks instead of guessing.
- **Hand back control:** the user can grab the mouse or press `Esc` at any time; the executor stops after the current step and reports.

## 7. Privacy (a story the jury rarely hears; Marble's product depends on it)
- Capture runs only inside our own workspace tabs, never system-wide (stretch: clipboard watcher for real Excel).
- Password and `autocomplete="cc-*"` fields are never recorded; typed text is capped, keys only as modifier combos.
- Events stay on disk locally (`~/Library/Application Support/pet/events.jsonl`); the brain sends only the compact step sequence and lead fields needed, never screenshots, to OpenAI.
- Langfuse shows exactly what went to the model, which we show on stage.

## 8. Modules in detail
### T0007 Notice: shell + capture (`app/src/main`, `app/src/preload/capture.ts`, `app/src/shared`)
- Forge + Vite + TS scaffold; workspace window with two tabs (leads sheet, mock LinkedIn); frameless always-on-top pet window bottom-right; tray icon with watch toggle.
- `capture.ts` in preload: listeners for `click`, `input` (debounced), `copy`, `paste`, `submit`, `hashchange`/`popstate`; builds selector (`data-testid` > `aria-label` > short CSS path); redacts; `ipcRenderer.send('capture', event)`.
- Main: capture bus → append `events.jsonl` → batch `POST /events` every 2 s → after each `submit`/`navigate`, `POST /detect` → apply the quiet rules (§6) → `pet:suggest`.
- Leads sheet tab: render `demo/leads.xlsx` as a table with `exceljs` (or SheetJS), cells carry `data-row`/`data-col` so captured copies get `rowRef`.
- **Done when:** with watch on, doing one lead by hand writes ~10 clean events to `events.jsonl`, and they show up in the brain.

### T0008 Recall: brain (`brain/`, `ai/prompts/`)
- FastAPI app, `uv run brain` on port 8787; pydantic mirror of §5.
- Detection, deterministic part: map events to tokens `(app, type, selector)`, find the longest sequence that repeats ≥2 times with varying `value`s; cut it into one "iteration" per lead row.
- LLM part (`ask_json` → `Pattern`): name the task, map varying values to sheet columns (`lead.name`), mark the message step `valueFrom: 'message'`, mark uncertain steps.
- `/plan`: draft one personalized message per remaining row from the user's two examples (`ask_json`, `gpt-6.1-terra`). `/explain`: summary + SOP markdown.
- Every step wrapped in `@observe(name="detect-pattern" | "draft-messages" | "explain-run")` so a demo run is one clean Langfuse trace (pairs with T0006).
- Develop against `demo/fixtures/two-leads.jsonl` from T0010 before live capture works.
- **Done when:** the fixture returns a correct `Pattern` with confidence ≥0.75 and 8 remaining rows.

### T0009 Ask: pet UI (`app/src/pet/`)
- React in the pet window: idle pet (small animated sprite or emoji), recording dot, DM-style bubble with the suggestion and choice buttons, inline message editor for "Edit message", progress list during a run ("✓ Anna Müller, ✓ Tom Becker, ⏸ Jan Weber: two profiles found, which one?"), final explanation card with "Save as skill" and seconds saved.
- Skills drawer: list of saved skills with "Run again" and the SOP text (stretch: time-saved KPI).
- Uses only IPC channels from §5; build first against a fake IPC that replays a scripted sequence, so it is independent of capture and brain.
- **Done when:** the scripted sequence (suggest → approve first message → progress → pause → done → saved) looks good enough for stage.

### T0010 Finish + demo (`app/src/executor/`, `app/src/preload/actuator.ts`, `demo/`)
- `demo/mock-linkedin/`: a static, LinkedIn-like page in our own styling (no LinkedIn logo or brand assets): search box, result list, profile page, "Message" button, message dialog with send. Stable `data-testid`s. Optional hard cases: two people with the same name, one lead with no profile.
- `demo/leads.xlsx`: 10 fictional leads (name, company, role, note). `demo/fixtures/two-leads.jsonl`: recorded events of two hand-done leads (for T0008).
- Executor: for each row × step, attach `webContents.debugger` (CDP) to the target tab; `navigate`, `click` (by selector, via `Input.dispatchMouseEvent` at the element's centre), `type` (`Input.insertText`), `submit`; wait for selector; screenshot per row (`Page.captureScreenshot`) for the after-review. `actuator.ts` draws the highlighted fake cursor moving to each target.
- Pause on `uncertain` steps or on ambiguity → `run:paused`, resume on `run:resume`; `Esc` stops.
- **Done when:** given a `Pattern` and 8 rows, it messages all 8 on the mock page, pauses once on the ambiguous lead, and returns a `RunReport`.

## 9. Milestones (Munich time)
| When | Milestone | Proof |
|---|---|---|
| **Fri 23:30** | **M0 walking skeleton** (replaces T0003): app opens both windows; one click in mock LinkedIn reaches the brain; brain returns a dummy suggestion; pet shows a bubble. Brain `/detect` goes through `ask_json` and appears in Langfuse. | 30-s screen recording, tag `demo-ok-0` |
| **Sat 10:00** | **M1 notice + recall:** live capture of two leads → `Pattern` → real suggestion in the pet. Mock LinkedIn and leads sheet finished. | Fixture test green |
| **Sat 12:00** | **Scope freeze.** Anything not in the demo path is cut (posting content, voice, dashboard). | `PROGRESS.md` decision line |
| **Sat 16:00** | **M2 end-to-end:** suggest → approve first draft → 8 leads done → one pause → explanation → skill saved. | Tag `demo-ok-1` |
| **Sat 20:00** | **Feature freeze.** Only bugs, polish, `LLM_CACHE=on` rehearsal, backup recording, README, Langfuse 1-min video (T0006). | `DEMO.md` checklist |
| **Sat 23:30** | **Submit.** | |

## 10. Demo script (draft for T0005)
1. Watch is off. "Sarah has 10 leads in a spreadsheet and messages each one on LinkedIn. 3 minutes per lead."
2. Turn watch on (dot appears). Do lead 1 and lead 2 by hand, ~1 minute fast-forward feel.
3. Pet waits until the second message is sent, then: "You messaged 2 leads the same way. Should I do the other 8?" Choices: **Do all 8 · Just the next one · Edit the message · Not now**.
4. Pick "Do all 8". It shows the first drafted message, user approves. Highlighted cursor works through the leads.
5. It pauses on "Jan Weber: two profiles found, which one?" User picks. It continues.
6. Done card: "Messaged 8 leads, skipped 0, ~22 min saved." Save as skill → SOP appears in the skills drawer.
7. 10 s Langfuse trace: what went to the model and what it cost.

## 11. Cut list (in this order if we are late)
1. Skills drawer "Run again" (keep save + SOP text).
2. Ambiguous-lead pause (keep first-message approval).
3. Cursor highlight animation (keep progress list).
4. Live capture → replay `two-leads.jsonl` through the same pipeline on stage.

## 12. Stretch (only after M2)
Real Excel via a clipboard watcher + active-window title; post-content use case; voice cue; after-review video from per-row screenshots; time-saved KPI dashboard.

## 13. Open questions for the team
- Team size and handles: fill the `owner` of T0007–T0010 (with 3 people, T0007 also takes the executor and T0010 keeps only `demo/`).
- Is the brain in Python OK for everyone, or does someone want TypeScript only? Python keeps Langfuse and the demo cache that T0006 already built.
- Submission format (ask organisers).
