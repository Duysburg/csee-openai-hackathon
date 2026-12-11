---
id: T0012
title: Specify discovery and recall in the build plan
owner: "@diersmann"
status: doing
priority: high
paths: [PLAN_Gerrit.md, tasks/T0007-notice-shell-capture.md, tasks/T0008-recall-brain.md, tasks/T0009-ask-pet-ui.md, tasks/T0010-finish-executor-demo.md]
---
## Goal
Align the four unassigned planning briefs with v3, leaving implementation and staffing unclaimed.
Define both interactions, permission boundaries and demo checks in PLAN_Gerrit.md. Preserve the initial PLAN.md.

## Needs from others

## For others
PLAN_Gerrit.md v2: §§1, 5–6 and 10 cover origin, approval, optional save and fresh-list recall. §15 specifies app-independent capture (signal table §15.1) and task detection (provenance → segmentation → alignment → recall). §16 lists design decisions with rejected alternatives and open questions for a reviewing agent. Proposal only: T0007 and T0010 would move to Python `sensor/` and `executor/`; their owners decide. Implementation stays with T0007–T0010.

## Log
- 22:55 v2: real Chrome + Excel instead of sandbox, app-independent signals and segmentation (§15), design rationale for review (§16)
- 22:20 restored PLAN.md from 024e2a6 and added the full proposal and Langfuse experiment in PLAN_Gerrit.md
- 22:17 documented both flows and acceptance checks
- 22:15 started
