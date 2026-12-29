# Wave Model

The one definition of the flow model. Read by `spec`, `plan-it`, `make-tasks`, and `execute`.

## Hierarchy

spec → sub-features → waves → stages → tasks

| Level | Meaning |
|---|---|
| Sub-feature | One complete increment of behavior. The spec defines the sub-features. |
| Wave | Exactly one sub-feature, with its full TDD cycle. |
| Stage | An ordered step inside a wave. |
| Task | One logical change inside one stage. |

```
Plan
├─ Tag: one short tag for the whole plan, used in every task title
├─ Sources: session | spec <path> | both
├─ Skill compliance ledger: skill | MUST rule | satisfied in (wave/stage/task) | N/A reason
├─ Wave W<n> = sub-feature SF-<id>   (serial; W<n+1> starts after W<n>'s verify task)
│  ├─ Shared contracts (types, interfaces, conventions, test tables)
│  ├─ Extra gate commands (optional)
│  ├─ Stage S1 contracts | S2 tests | S3 implementation   (non-TDD: S1 only)
│  │  └─ sub-stage S<m>a shared → S<m>b dependents; fan a stage out into disjoint-file tasks
│  │     └─ Task T<k>
│  ├─ Verify task
│  └─ Close task   (only when SF-<id> has a tracker Subtask key)
└─ Final close task   (one per plan, after the last wave)
```

## Spec Sub-feature Fields

| Field | Content |
|---|---|
| ID | `SF-<n>` |
| Name | Short name |
| Behavior | What the sub-feature does |
| User stories covered | User story numbers |
| Depends on | Earlier SF only |
| Done-when | Checkable acceptance criteria |
| Tracker key | Subtask key. `/flow:add-to-roadmap` writes it. Empty without a tracker. |

1. The list is ordered.
2. No file paths.

## Wave Rules

1. One wave = one sub-feature: `W<n>` = `SF-<id>`.
2. A plan can split a spec sub-feature into `SF-<n>a`/`SF-<n>b`.
3. Never merge sub-features. Never reorder sub-features.
4. Waves are always serial.
5. Each wave ends compiling, tests green, pre-commit passing.
6. Plan every wave for that end state, also when verification is skipped.

## Stage Rules

| Wave type | Stages |
|---|---|
| TDD | S1 contracts (types, interfaces, stubs, mocks) → S2 tests (table-driven, must fail) → S3 implementation (tests must pass) |
| Non-TDD | S1 only |

1. Split a stage into the most tasks with disjoint file sets. One task only for files that must change together, or that share 60% or more of their changes.
2. Put shared files other tasks depend on in an earlier sub-stage `S<m>a`; dependents fan out in `S<m>b`.
3. Tasks in a stage run in parallel.
4. Stages run in order.

## Ownership Rule

1. A file belongs to at most one task in a stage.
2. The same file can appear in a later stage or wave.
3. Disjoint files plus met dependencies are the only conditions for two tasks to run in parallel.

## Task Definition

1. One logical change in one stage.
2. Own the smallest set of files that must change together, or share 60% or more of the same changes so one agent keeps them consistent. Independent files go in separate tasks.
3. Any number of edits per file.
4. No artificial file cap; group by dependency, not count.

## Task Fields

All fields are required.

| Field | Content |
|---|---|
| Title | `[<tag>] W<n>.S<m>.T<k> <name>` |
| Wave | `W<n>` = `SF-<id>` |
| Stage | `S1`, `S2`, `S3`, or a sub-stage |
| Files | Every file the task owns in this stage |
| Changes | Every edit, per file, with full detail |
| Shared contracts | In the plan: the wave section names its contract sections by exact heading. In the tracker: `make-tasks` writes them once per wave to the temporary file `/tmp/flow-make-tasks/<plan file name without .md>/W<n>-contracts.md` (cleared at restart; the plan stays the source of truth), and each task names that file and the plan sections it cites |
| Test cases | Table-driven cases (S2 tasks, and S3 tasks that make them pass) |
| Self-check | One compile/build command for the touched package. No test suite. Runs without asking. |
| Agent | An agent name from the agent table, or `main-thread` |
| Done-when | Checkable acceptance criteria |
| Blocked by | All tasks of the previous stage or sub-stage. First stage: the previous wave's verify task. W1 first stage: none. |

## Verify Task

One per wave. Title `[<tag>] W<n>.verify`. Blocked by all tasks of the wave's last stage.

| Field | Content |
|---|---|
| Wave | `W<n>` = `SF-<id>` |
| Extra gate commands | Commands the plan lists for the wave, for example the project's coverage target |
| Procedure | The steps below |

Procedure:

1. Read the verify choice from the tracker. If a choice exists, apply it. Do not ask.
2. If no choice exists, ask through the host question mechanism in the Flow agent routing reference. Offer "Run for this wave", "Run for every wave", and "Skip for every wave".
3. On "Run for every wave": write "run — user choice at W<n>" into every remaining verify task.
4. On "Skip for every wave": mark every remaining verify task completed with "skipped — user choice at W<n>". Stop here.
5. Run `pre-commit run --files <every file the wave changed>`.
6. Run the wave's extra gate commands.
7. Check each task's changes against its plan entry and the wave's done-when list.
8. Fix every failure. Run steps 5–7 again until all pass.

Rule: If the user said run, run. If the user said skip, skip. No exceptions.

## Close Task

One per wave whose sub-feature has a tracker Subtask key. Title `[<tag>] W<n>.close`.
Blocked by `W<n>.verify`. Blocks nothing. It marks the Subtask done.

| Field | Content |
|---|---|
| Wave | `W<n>` = `SF-<id>` |
| Subtask key | The spec sub-feature's `Tracker key` |
| Comment | How this wave implemented the sub-feature: behavior, files, tests. |
| Agent | `main-thread` |
| Procedure | The steps below |

1. A split sub-feature closes only in its last wave.
2. No Subtask key: no close task.

Procedure (operations: `${CLAUDE_PLUGIN_ROOT}/skills/sync-issues/references/issue-tracker.md` part F):

1. Read the wave's verify task.
2. If verify was skipped, ask through the same host question mechanism. Offer "Mark done unverified" and "Leave open".
3. On "Leave open": mark this task completed with "left open — user choice". Stop.
4. Post the Comment field, updated with the wave's actual changes ("Add comment").
5. List the Subtask's children ("List items"). Include children this spec did not create.
6. Any child not done: leave the Subtask open. Comment the open child keys. Stop.
7. Set the Subtask state to done ("Set state").
8. Jira: use the Done transition from `listJiraIssueTransitions`. None found: ask the user.
9. Read the Subtask back ("Get by key"). Confirm its state is done.

## Final Close Task

One per plan. Title `[<tag>] final.close`. Blocked by every verify and close task. Blocks nothing.

| Field | Content |
|---|---|
| Spec | The spec path from Sources. None for a session-only plan. |
| Story key | The spec's `Tracker Story` key. Empty without a tracker. |
| Agent | `main-thread` |
| Procedure | The steps below |

Procedure (operations: `${CLAUDE_PLUGIN_ROOT}/skills/sync-issues/references/issue-tracker.md` part F):

1. Read every stage, verify and close task in the native tracker or, where native tasks are unavailable, in `docs/tasks/<plan filename>`.
2. Any of them not completed: report them. Leave the spec and Story open. Stop.
3. If a verify was skipped or a Subtask left open, ask through the same host question mechanism.
4. Options: "Mark done", "Leave open". On "Leave open": mark this task completed. Stop.
5. Spec set: mark it done with the Flow documentation author from `references/agent-routing.md` at the plugin root.
6. That sets frontmatter `status: implemented` and the plan-index row to `✅ Implemented`.
7. Run `validate` unscoped. It must print `FAILURES: 0`. Relay every WARN line.
8. No Story key: mark this task completed. Stop.
9. List the Story's children ("List items", parent = Story key).
10. Include children this spec did not create.
11. Any child not done: leave the Story open. Comment the open child keys. Stop.
12. Post a summary comment ("Add comment"). Set the Story state to done ("Set state").
13. Jira: use the Done transition, as in the close procedure.
14. Read the Story back ("Get by key"). Confirm done. Mark this task completed.

Rule: Never mark a parent done while any child is open, in any tracker.

## Post-wave Tasks

Owner reminders, doc tasks, and feedback.

1. Blocked by the last verify and close tasks.
2. Block nothing.
3. Feedback is last.

## Plan Skeleton

`plan-it` writes the skeleton right after it sets the sub-features, before detailed planning. It then fills that same skeleton. It never rebuilds it.

Placeholder marker: `<<UNFILLED>>`. It is the one token for any part not yet decided. A hint may follow it on the same line. A marker means the part is unapproved. `plan-validation.md` V16 fails on every remaining marker, and `make-tasks` refuses a plan that holds one.

The skeleton holds, in this order:

| Part | Skeleton content |
|---|---|
| Banner | First line: `<<UNFILLED>> SKELETON, NOT APPROVED`. Delete it last, after every other marker is replaced. |
| Header | `Tag`, `Sources`: real values. |
| Compliance ledger | The columns of "Compliance Ledger". One row `<<UNFILLED>>` per column until step 8. |
| Change-site reading ledger | Columns: path, read?, facts relied on. One row `<<UNFILLED>>` per wave. |
| Waves | One section per sub-feature, in spec order, with the real ID `W<n>` = `SF-<id>`. A split sub-feature has its `SF-<n>a`/`SF-<n>b` waves. |
| Per wave | Shared contracts and extra gate commands: `<<UNFILLED>>`. Stages S1, S2, S3 for a TDD wave, S1 only for a non-TDD wave. One task slot `W<n>.S<m>.T1` per stage, with every field of "Task Fields". |
| Task slot | `Title`, `Wave`, `Stage`: real. `Blocked by`: the proposed dependency per "Task Fields". `Files`, `Changes`, `Shared contracts`, `Test cases`, `Self-check`, `Agent`, `Done-when`: `<<UNFILLED>>`. |
| Verify row | `W<n>.verify` with the fields of "Verify Task". `Blocked by`: all tasks of the wave's last stage. `Extra gate commands`: `<<UNFILLED>>`. |
| Close row | `W<n>.close`, only for a sub-feature with a Tracker key (last wave only for a split one). `Subtask key`: real. `Comment`: `<<UNFILLED>>`. |
| Final close | `final.close` with the fields of "Final Close Task". |
| Post-wave tasks | Owner reminders, doc tasks, then feedback last. Each with its fields, `<<UNFILLED>>` where undecided. |

Filling rules:

1. Fill a slot in place. To split a stage into more tasks, copy the slot and renumber `T<k>`. Update `Blocked by` of the dependents.
2. A wave, verify row or close row is never removed. A wave moves only when the spec order says so, and `plan-it` never reorders.
3. Replace each marker with the decided text. Do not leave a hint behind.
4. Re-read this section before step 4 and step 12 of `plan-it`.

## Agent Table

Set the plan's `Agent` to the identifier for the active host using `references/agent-routing.md` at the Flow plugin root.

| Primary file type of the task | Agent role |
|---|---|
| `.go` | Flow Go engineer |
| `.py` | Flow Python engineer |
| `.ts` backend (no JSX) | Flow TypeScript engineer |
| `.java` | Flow Java engineer |
| `.tsx`, `.jsx`, React `.ts` | `react-atomic-aesthetics:implementer` if available |
| docs governed by docsmith | Flow documentation author |
| any other type, or the agent is not available in the session | `main-thread` |

1. Never use general-purpose.

## Commit Rule

1. Never commit. Never offer or suggest a commit. Commit only when the user asks.

## Compliance Ledger

| skill | MUST rule | satisfied in (wave/stage/task) | N/A reason |
|---|---|---|---|
