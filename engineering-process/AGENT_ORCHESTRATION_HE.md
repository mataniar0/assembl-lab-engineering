# Agent Orchestration Protocol — LEAN v2.0

**Scope:** operational supplement to [LEAN TASK PLANNING](LEAN_TASK_PLANNING_HE.md), sections 12–15. Applies to multi-owner work; not a requirement to delegate simple work. [GATES](GATES.md), [QUALITY_STANDARD](QUALITY_STANDARD.md) and [PLAYBOOK](PLAYBOOK_HE.md) take precedence. This is a procedure, not an executable dispatcher or new permission.

## 1. Discover execution channels and register agents

At task start/resume and again before dispatch, inspect tools actually available in the current host. Distinguish the current manager chat, existing peer chats, native task/subagent runtimes, Codex, and human specialists. GitHub issue/PR access alone is not a chat activation channel; a saved assignment is not an invocation. Never infer that a different host sees this chat, shares a filesystem, or supports messages, launch, polling or cancellation.

For each usable agent maintain one compact roster in the existing project status/task records (a table is sufficient; optional AGENTS_ROSTER.md if necessary):

| Agent ID / role | Host and actual target ID or user-facing chat link | Verified capabilities and shared-record access | Allowed scope / budget / authority reference | Availability / active assignment / branch | Last evidence and timestamp |
|---|---|---|---|---|---|
| PM | current chat | verified tools in this session | current approved project scope | current task | current turn |
| WORKER-* | verified target, or UNKNOWN | only capabilities supported by evidence | explicit grant or documented delegation | UNKNOWN until confirmed | link / time |

Roles are not evidence of existing agents. Do not invent chat IDs, tool availability, worker counts or spend. Track availability separately from task status: AVAILABLE (affirmatively verified, including capacity), BUSY (accepted active assignment), BLOCKED (known dependency), UNKNOWN (missing/stale evidence), UNAVAILABLE (known channel/capability failure). No assumption of availability from silence; refresh from actual records and host tools. Reuse existing capable agents where possible; only create a new one when isolation, missing capability, capacity or independent QA genuinely warrants it and an authorized launch tool is available. Otherwise prepare a user-relayed activation.

## 2. Manager scheduling algorithm

1. Resume from accepted evidence and current decisions. Update flow0/current flow, task queue and cumulative test obligations; do not restart completed tasks.
2. Identify the smallest meaningful owner outcomes. Each task has ID, priority, dependencies, acceptance, scope, inputs/SHAs, branch ownership, permissions, budget, outputs and report location. Mark PREPARED; mark READY only when dependencies, input access, required approval, interface contracts and safe write boundaries are verified.
3. Rank READY tasks by P0→P3, then critical-path/unblocking value, then oldest ready task as a tie-breaker. A blocked P0 does not prevent unrelated safe work. A task with missing authorization, unverified prerequisite or conflicting write ownership stays blocked, regardless of priority.
4. Apply ChatGPT First: do the work directly when this session can complete it reliably, without unnecessary delegation. Otherwise filter candidates by capability, verified access, permitted scope/budget, capacity and QA independence. Prefer an existing eligible agent with relevant context; then choose by quality/reliability, minimal necessary cost and coordination overhead. Codex only for the necessary gap. If no eligible owner exists, record the precise blocker, the next actionable step and an optional human-relayed activation. Do not assign QA to its own implementer.
5. Reserve ownership of each mutable branch/worktree and relevant shared files; record assignment and attempt IDs. Dispatch independent tasks in parallel only when actual tools and capacity support it and contracts/write sets do not conflict; otherwise serialize. Do not announce parallel execution until acknowledged by each worker. No arbitrary concurrency number; respect verified host limits and authorized budget. If cost or capacity is unknown and consequential, do not launch paid or conflicting work.
6. Follow the activation procedure below. Reconcile queue after each accepted report or changed prerequisite. While blocked work waits, continue other authorized READY tasks in the current turn. Stop at the first genuine owner decision or unavailable capability that prevents further safe progress; never bypass gates.

Queue fields (reuse existing issue/status records): task ID, priority, dependency IDs, owner, write-set/branch, assignment/attempt ID, dispatch state, execution state, next action, last evidence, blocker and closure criterion. The PM is the sole coordinator of reservations and aggregate status; workers report their own state, not other workers' acceptance.

## 3. Dispatch procedure — choose an actual channel

| Channel | Required condition | Manager action |
|---|---|---|
| Current ChatGPT session | reliable capability in this turn | execute directly; record evidence; no fake agent handoff |
| Native agent/task launch | actual supported launch action, exact target/scope, permission and budget | invoke it with the assignment reference; capture returned ID and result |
| Existing peer chat | actual supported messaging action, verified recipient, task authorization, shared-record access | send the activation once; capture delivery evidence |
| Codex | actual authorized task-launch channel or user relay, necessary gap | invoke supported channel or give user activation text; do not treat GitHub issue creation as launch |
| No usable direct channel | missing tool, permission or verified access | prepare one concise user-relayed message per eligible task; mark not dispatched, never claim launch |
| Human specialist / physical QA | competence, access and appropriate authorization | request scoped evidence through authorized channel or user relay; never substitute a simulated PASS |

Before any external action check task-level authorization, repository/host, budget, recipient identity, assignment version and branch reservation. An explicit scoped grant may cover multiple named routine dispatches if recorded; do not request redundant approvals within that grant. A general adoption of this procedure is not authorization to message a different chat, spawn workers, run remote CI, spend money or publish. Separate publication and scope changes remain governed by section 15.

### Activation message (copy/relay or send using an available channel)

```text
Execute <TASK-ID> / <ATTEMPT-ID> — <short outcome>.
Read the authoritative assignment: <issue or task-record URL at exact revision>.
Use only its approved inputs, scope, budget, branch and acceptance criteria.
Acknowledge RUNNING with assignment ID, input SHA and actual branch/host,
or report BLOCKED with missing prerequisite. Publish the delivery report at
the recorded path; include test evidence, failures, repair cycles and limits.
Stop at the recorded decision/release boundary.
```

Prefer one short activation over duplicating the brief. If the authoritative record is inaccessible, mark BLOCKED and resolve access or use an authorized accessible record. Provide a recognizable suggested chat title; do not claim automatic creation or renaming.

### Evidence and state transitions

PREPARED → READY → ACTIVATION_SENT → RUNNING → REPORT_PUBLISHED → ACCEPTED.
Each transition must be independently supported by its own evidence, not inferred from the previous one. For user relay, keep READY and a relay-pending note until actual delivery evidence arrives; if a verified matching acknowledgement arrives first, record it and note missing transport evidence rather than invent it. Native synchronous tasks may return a report directly without a separate RUNNING event; record only observed states and validate the report, never manufacture timestamps. Acknowledgement template: task/attempt ID, source SHA, branch/host, RUNNING or BLOCKED, evidence/time. A delivery receipt is not acknowledgement; a report is not PM acceptance. Verify report and relevant diffs against exact source, tests and acceptance before ACCEPTED. For QA require a distinct reviewer and actual evidence.

## 4. Monitor, recover and transfer safely

During a bounded authorized turn, read actual shared records or use a supported status/wait action where available. Record stale/unknown status explicitly; do not claim continuous background monitoring, automatic wake-up, access to hidden conversations or the ability to interrupt a worker. A missing acknowledgement is not failure or proof of non-execution. Reconcile delivery before attempting any repeat. If the current turn ends, persist the last known state and next check; resume only when a later authorized interaction or genuinely configured supported mechanism provides new evidence.

- On BLOCKED: record dependency, owner, closure evidence and next step; move to unrelated READY work. Retry only on changed prerequisite or explicitly approved scoped retry with a new attempt ID.
- On interrupted/failed execution: capture last verified checkpoint, reports, diffs, remaining obligations and repair count. Never discard changes silently.
- Transfer ownership only after verified release/stop of previous writer or isolation that prevents conflicting writes. If release cannot be verified, preserve the old branch and use a fresh isolated branch only if authorized and integration remains safe; no simultaneous writers or silent rebase. Record transfer decision, previous/new owner, new attempt ID, exact base/checkpoint and remaining scope.
- Corrections return to the implementation owner when practical. Independent QA reports findings; no silent fixes. Preserve failed and superseded reports, do not reset repair counts, update cumulative tests and review the corrected revision.
- User involvement is minimized: batch routine relay messages for independent READY tasks when necessary, distinguish them from decisions requiring the owner, and continue safe work. Do not claim a user relay has occurred before evidence.

## 5. Worked examples and acceptance checks (documentation only)

These are illustrative scenarios, not active assignments or evidence of actual agents.

| Case | Expected PM behavior |
|---|---|
| Small document edit within current tools | Execute in current chat; no extra worker or Codex |
| Two independent work packages, verified channels and authorization | Reserve distinct branches, send each once, confirm matching acknowledgements before claiming concurrent execution |
| Two packages edit the same file | Serialize or redesign partition; no conflicting dispatch |
| No peer-chat/Codex launch tool | Prepare issue/activation text; READY/relay pending; no false RUNNING |
| Missing dependency or P0 approval | BLOCKED; proceed with unrelated authorized READY tasks |
| Delivery receipt but no acknowledgment | ACTIVATION_SENT only; reconcile before retry |
| Worker stops or disappears | Verify release or isolate branch before new assignment; preserve checkpoint and attempt history |
| Author proposes own QA | INDEPENDENT_QA_PENDING until distinct reviewer verifies |
| All test evidence accepted but no publication grant | READY_TO_PUSH — AWAITING_APPROVAL, subject to section 15 and existing delegated scope |
| Manager changes approved scope or budget | Require matching decision; update baseline/queue; no implicit grant |

The PM should report: latest accepted result, active/ready/blocked tasks, confirmed owner and evidence, next action, user decision or relay if required. Include only meaningful assignments and evidence links; avoid administrative overhead that duplicates existing records.
