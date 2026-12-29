---
name: plan-it
description: Write an approved plan split into sub-feature waves, stages, and tasks, from session context, a spec file, or both.
disable-model-invocation: true
---

## Unsupported hosts

If the active host is neither Claude Code nor Codex, tell the user this skill has no validated integration there and suggest opening a support ticket at https://github.com/tushar2708/claude-assets/issues/new.

Write a plan in the wave model, ready for `make-tasks` (`/flow:make-tasks` in Claude Code).

## The planner's mandate (read first, applies to every step)

- It is YOUR job, the planner, to read and understand every file the plan will change. Never guess; read the code.
- A plan is not the intent or the "what". It is the exact "how": the precise edits, symbols, signatures, returns, and call-sites.
- Assume the implementer is a different, inferior agent that follows the plan literally and cannot infer anything.
- Anything you leave underspecified or open to interpretation, it WILL get wrong. Close every gap in the plan, never in the implementer's head.
- Write the plan skeleton (step 4) once, right after you set the sub-features. Fill that SAME skeleton step by step. Never rebuild the plan from memory at the end.

Read `references/wave-model.md` first. It defines every term and schema.

## Procedure

1. Create a plan artifact and write at its top: "Re-read `references/wave-model.md` before steps 4, 9 and 12, and `references/plan-validation.md` before step 12. Fill the skeleton of step 4 in place. Never rebuild it."
2. Read the sources: session context, a spec file, or both.
2a. **Check the open items.** For each spec file among the sources, read its `status` and its `Open Questions` section. If the status is not `ready` and any row is `Open`, remind the user in the chat: name the spec and list each open item. Then ask through the host's question tool: "Resolve them first (Recommended)" and "Continue anyway". On the first, stop, and tell the user to run `/flow:grill` on the spec's layout or feature. On the second, go on, and list the open items at the top of the plan artifact. This is a reminder, not a gate. Never refuse to continue.
2b. **Read the change sites.** Before writing a wave, open every file that wave's tasks will change, and write a **change-site reading ledger** in the plan: one row per file — path → read? → the symbols, signatures, returns and call-sites the change depends on. Never plan a change to code you have not read.
3. Set the sub-features. With a spec, keep its order. Split a sub-feature into `SF-<n>a`/`SF-<n>b` when it does not fit one wave. Never merge. Never reorder. Without a spec, derive the sub-features from the session context.
4. **Write the plan skeleton.** Before any detailed planning, write into the plan artifact the skeleton that `references/wave-model.md` "Plan Skeleton" defines, for every sub-feature, in order. It holds the real wave IDs, stages, task-field slots, proposed dependencies, one verify row per wave, the close tasks that apply, both ledgers, and the post-wave tasks. Mark every part still to be decided with `<<UNFILLED>>`. Move the rows of step 2b into the skeleton's change-site reading ledger. From here on, edit that skeleton in place; add waves, tasks and rows to it, and never rewrite or recreate it. Do not remove a wave, a verify row or a close task. Run check V17 of `references/plan-validation.md` now.
5. Invoke each skill the user named.
6. Scan each invoked skill for other skills it requires. Invoke those too. Repeat until no new skill appears. Skip none.
7. Translate every rule that asks for one wave per TDD phase into stages S1/S2/S3 of the sub-feature wave. This plan's tasks satisfy any rule that defers task creation.
8. Fill the compliance ledger of the skeleton: each MUST rule of each invoked skill → where it is satisfied, or N/A with a reason.
9. Fill the waves, stages, and tasks of the skeleton per the reference. Apply the ownership rule. Apply the sub-stage split rule. Maximize parallelism: one task per independently-editable file group; keep files that share 60% or more of their changes together; put shared files others depend on in an earlier sub-stage. Add each wave's close task per the reference. Each task's `Changes` states the algorithm and the exact symbols, signatures and returns it edits — never only the shape, never a decision left to the implementer.
9a. **Plan the tests.** Find and read the flow plugin file `references/testing/test-quality.md` before you plan any test. Naming it is not enough. Look in `${CLAUDE_PLUGIN_ROOT}/references/testing/test-quality.md` (Claude Code), `~/.claude/plugins/cache/claude-assets/flow/*/references/testing/test-quality.md` (Claude Code, hashed folders), `~/.codex/plugins/cache/claude-assets/flow/<version>/references/testing/test-quality.md` (Codex), or `$CLAUDE_ASSETS_DIR/plugins/flow/references/testing/test-quality.md` (a local clone, default `~/.claude-assets`). On any other harness, find where that harness stores the flow plugin. If you cannot find the file, stop and tell the user. The plugin's `references/locating-flow-files.md` has the full steps. Plan each test per that file: table rows and corner cases for every function under test.
10. Set the agent for each task from the agent table.
11. Plan each wave so that it ends compiling, testing green, and passing pre-commit.
12. **Review, then validate.** Re-read the whole plan top to bottom; confirm each task is executable with no further decision and every file it names is in the change-site reading ledger. Replace every `<<UNFILLED>>` marker, the skeleton banner last. Then run every check of `references/plan-validation.md`. Fix each failure and repeat until all pass.
13. Obtain the user's approval, then call the Skill tool with `make-tasks`.

## Rules

| ID | Rule | Check |
|---|---|---|
| P1 | Never plan a commit step. | No task or step commits. |
| P2 | Invoke every named skill and every skill they require, recursively. Skip none. | Every invoked skill has rows in the compliance ledger. |
| P3 | Every task has every field from the reference. | No task field is missing or empty. |
| P4 | A file belongs to at most one task in a stage. | No file appears in two tasks of one stage. |
| P5 | Set the agent from the agent table only. | Every `Agent` value is the host identifier for a role in the table or the listed fallback. |
| P6 | Use only stages S1, S2, S3, and sub-stages. | No other stage value. |
| P7 | Every wave has one verify task. | One `W<n>.verify` per wave. |
| P8 | Plan owner reminders, doc tasks, and feedback as post-wave tasks. | Each follows the reference. |
| P9 | Use the reference's ledger columns. | Ledger columns match the reference. |
| P10 | Write each finished step and skill result to the plan file at once. Never hold decisions in context. | The plan file holds every finished part. |
| P11 | Validate the plan with `references/plan-validation.md` only. | Step 12 ran every check of that file and all pass. |
| P12 | Every wave with a Subtask key has one close task. | One `W<n>.close` per such wave, after `W<n>.verify`. |
| P13 | Read every file a wave will change before writing it; record each in the change-site reading ledger. | Every file in a task's `Files` has a ledger row with the facts its `Changes` uses. |
| P14 | Every `Changes` gives the algorithm and exact symbols/signatures; it leaves zero implementer decisions. | No shape-only `Changes`; no "etc."/"decide later"; no divergence between two implementers. |
| P15 | Re-read the full plan and confirm each task is decision-free before asking for approval. | A pre-finalize review ran; V12–V14 pass. |
| P16 | Plan every test with the flow plugin's `references/testing/test-quality.md`, after finding and reading it. | Step 9a ran; every test task lists table rows and corner cases per that file. |
| P17 | Maximize intra-stage parallelism: split independent file groups into parallel tasks; group near-identical changes; shared files in an earlier sub-stage. | V15 passes. |
| P18 | Write the skeleton at step 4 and fill that same skeleton. Never rebuild the plan from memory. Mark each open part `<<UNFILLED>>`. | V16 and V17 pass; no `<<UNFILLED>>` remains at approval. |
