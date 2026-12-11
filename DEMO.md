# Demo

> The jury scores the demo, not the code. Owner: T0005. Rehearse twice, once with `LLM_CACHE=on`.

## What wins (patterns from past winners)
Juries score technical implementation, design/UX, impact and the quality of the idea (OpenAI Build Week 2026, 8 winners out of 8,000 projects). The winners share a shape:
- **One real user, one narrow pain, one measurable before/after.** Not a platform.
- **A deterministic core, the LLM does one constrained job** (extract, explain, draft). Scoring, geometry, rules stay in code.
- **A confirm step when the model is unsure:** the human picks, edits or retries.
- **Understand the challenge yourselves** before you prompt any agent (T0001 is a human task). Otherwise you build what everyone builds.
- **Use the sponsors in the core flow:** their API or data, plus a visible trace and one eval score (Langfuse).
- **Ambitious idea, small build:** one "wow" moment in the live script, nothing else on stage.

## Pitch (2-3 min)
| Part | Time | Content |
|---|---|---|
| Problem | 20 s | Who suffers, how often, what it costs. One concrete person, one number. |
| Solution | 15 s | One sentence: what we built, for whom. |
| Live demo | 60-90 s | The script below. One flow, no tour of features. |
| Why it matters | 20 s | The before/after number, tied to the partner's business. |
| What's next | 15 s | One step that would make it a product. |

## Live script
1. _(starting state the jury sees)_
2. _(the one input we give)_
3. _(the "wow" moment: what the system does)_
4. _(the result and the number)_

## Backup plan (assume the WiFi dies)
- **Cache:** rehearse with `LLM_CACHE=on`. On stage, the same inputs are answered from `.llm-cache/`, offline and identical.
- **Recording:** a screen recording of the working flow on the presenting laptop, ready to play.
- **One laptop** runs the demo. Its `.env`, cache and browser tabs are prepared 30 min before.
- **Traces:** if it helps the story, show the Langfuse trace of the demo call (Langfuse is a partner).

## Jury questions (prepare one-line answers)
- How is this different from what the partner already does?
- What happens when the model is wrong? Who catches it?
- What data does it need, and where would that come from in production?
- What does one run cost, and how does it scale?
- What did you build in these 36 hours, and what was given?
