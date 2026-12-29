# Plan Validation

The one list of plan checks. Read by `plan-it` and `make-tasks`. Terms are defined in `wave-model.md`.

| Caller | When | On a failure |
|---|---|---|
| `/flow:plan-it` | After it writes the plan, before ExitPlanMode. | Fix the plan. Run all checks again. Repeat until all pass. |
| `make-tasks` | Before it creates any task. | STOP. Tell the user which check failed, with the plan line. Create no task. |

Exception: for `make-tasks`, a missing close task (V11) is no failure. Its rule M8 adds it.

## Checks

| ID | Check | Fails when |
|---|---|---|
| V1 | The compliance ledger exists with the columns of `wave-model.md`: skill, MUST rule, satisfied in, N/A reason. | The ledger is missing, or a column is missing. |
| V2 | A file belongs to at most one task in a stage. | One file appears in two tasks of one stage. |
| V3 | Every task has every field of `wave-model.md` "Task Fields". Post-wave tasks included. | A field is missing or empty for any task. |
| V4 | Every wave has exactly one verify task `W<n>.verify` with the fields of `wave-model.md` "Verify Task". | A wave has no verify task, or more than one. |
| V5 | Waves are serial. | A wave starts before the previous wave's verify task. |
| V6 | Every stage value is S1, S2, S3, or a sub-stage S<m>a, S<m>b. | Any other stage value. |
| V7 | Every `Agent` value is a row of the `wave-model.md` agent table. | An agent is not in the table. |
| V8 | No task or step commits. | A task or step commits or offers a commit. |
| V9 | Owner reminders, doc tasks, and feedback are post-wave tasks. Feedback is the last task. | One of them is inside a wave, or feedback is not last. |
| V10 | Every plan section that a wave's shared contracts name exists in the plan file. | A named section does not exist. |
| V11 | Each wave with a Subtask key has one `W<n>.close` per "Close Task". | A close task is missing, duplicated, or in a non-last split wave. |
| V12 | Every file named in any task's `Files` appears in the change-site reading ledger with the concrete facts (symbols, signatures, returns, call-sites) its `Changes` relies on. | A task's file is absent from the ledger, or the ledger lacks the facts its `Changes` depends on. |
| V13 | Every task's `Changes` gives the algorithm and the exact symbols/signatures/returns it edits, leaving no implementer decision. | A `Changes` is shape-only, says "etc."/"as needed"/"decide later", or two implementers could diverge. |
| V14 | Every symbol, return shape, or consumer a `Changes` touches is defined in the plan or recorded (verified against source) in the reading ledger. | A referenced symbol, return, or consumer is neither defined nor verified. |
| V15 | Within each stage, independent files are split into separate parallel tasks; shared files others depend on are in an earlier sub-stage. | A stage has one task owning multiple independently-editable files that share under 60% of their changes and need not change together. |
| V16 | The plan holds no placeholder marker `<<UNFILLED>>`, including the skeleton banner. | The token `<<UNFILLED>>` appears anywhere in the plan. |
| V17 | Every sub-feature of the active spec (or of the session context) has its wave `W<n>` and its verify row `W<n>.verify` in the plan, in spec order. | A sub-feature has no wave or no verify row, or the order differs from the spec. |

V17 runs at skeleton time (`plan-it` step 4) and again at step 12. V16 runs from step 12 on.

## Procedure

1. List every task of the plan, verify and post-wave tasks included.
2. Run V1 to V17 in order. At `plan-it` step 4, run V17 only.
3. For each check, record PASS or FAIL with the plan line of each failure.
4. Act on a failure as the caller row says.
