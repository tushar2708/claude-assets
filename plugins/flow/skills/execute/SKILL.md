---
name: execute
description: Execute approved Flow work items in wave, stage, and task order, using the native tracker or Flow's file tracker.
---

# Execute

Run approved work items in wave, stage, and task order. Make no design decision.

## Resolve the task source

1. Identify the approved plan at `docs/specs/<plan filename without .md>/<plan filename>`, or, for a sprint spec, at `docs/specs/brainstorm-<NN>-<slug>/<plan filename without .md>/<plan filename>`.
2. Read the shared plugin resource `assets/tracking/README.md` and resolve exactly one local tracker plus every configured cloud tracker.
3. In Claude Code, read the native Flow work items with `TaskGet` and update them with the native task operations.
4. In Codex, or any host without a native dependency-aware task tracker, read `docs/tasks/<plan filename>`. Stop and ask the user to run `make-tasks` if the file does not exist.
5. For the file tracker, treat the Epic tables as the execution queue and the linked Wave sections as the authoritative item descriptions. Update both the table row and section status after every state transition: `⏳` while waiting, `🔄` while in progress, `✅` when complete, and `⛔` when blocked.
6. When a task depends on table rows 1 and 4, write its status exactly as `⛔ #blocked by #1, #4` in both places. Do not execute it until every listed serial-number dependency is `✅`; then change it back to `⏳`.

## Check the spec's open items

Do this once per run, before the first item. Read the spec named in the plan's Sources: its `status` and its `Open Questions` section. If the status is not `ready` and any row is `Open`, remind the user in the chat: name the spec and list each open item. Then ask through the host's question tool: "Resolve them first (Recommended)" and "Continue anyway". On the first, stop and execute nothing, and tell the user to run `/flow:grill`. On the second, go on. This is a reminder, not a gate. Never refuse to continue.

## Procedure

1. For each wave in order, then each stage in order, run its ready items in parallel, one agent each.
2. Use the exact title, task text, agent, contracts, plan headings, self-check, and done-when fields from the task source.
   Resolve a planned Flow agent through `references/agent-routing.md` at the Flow plugin root before dispatch. If that exact role is unavailable on the active host, run its item in the main thread under the same role instructions and record the detour. Keep the planned `Agent` field and use no substitute agent.
2a. Before the first item that writes or changes a test, find and read the flow plugin file `references/testing/test-quality.md`. Naming it is not enough. Look in `${CLAUDE_PLUGIN_ROOT}/references/testing/test-quality.md` (Claude Code), `~/.claude/plugins/cache/claude-assets/flow/*/references/testing/test-quality.md` (Claude Code, hashed folders), `~/.codex/plugins/cache/claude-assets/flow/<version>/references/testing/test-quality.md` (Codex), or `$CLAUDE_ASSETS_DIR/plugins/flow/references/testing/test-quality.md` (a local clone, default `~/.claude-assets`). On any other harness, find where that harness stores the flow plugin. If you cannot find the file, stop and tell the user. The plugin's `references/locating-flow-files.md` has the full steps. Implement every test per that file, and check each test against it in the self-check.
3. Run each item's self-check. Read every changed file and verify it against the item before marking it complete.
4. On each status transition, update the local tracker and every configured cloud tracker using its file under `assets/tracking/cloud/`. If a cloud update fails, mark the local item `⛔`, record the failed tracker and error in its Markdown section, and stop before executing a dependent item.
5. Complete a wave's verify item, then its close item, before starting the next wave.
6. After all waves and the final review, complete the final close item.

## File-tracker status rules

- `⏳` → `🔄` when work begins.
- `🔄` → `✅` only after the self-check and main-thread review pass.
- For task dependencies, use `⛔ #blocked by #<serial>, #<serial>` and repeat those serials under `Blocked by` in the linked section.
- For a user decision, owner-run verification, or cloud-tracker failure, use `⛔ — <reason>` and state the reason in the linked section.
- Do not mark a parent item complete while any child or dependency remains open.

## Status questions

When the developer asks for the status or progress of the run, or where it stands, call the Skill tool with `execution-status` and answer from it. Do not answer from memory, and do not answer from the item you are working on.

## Run log

Keep a plain text file `run-log.txt` in the plan's folder, which is the folder that holds the plan file from step 1 of "Resolve the task source". Create it at the first write. It is a quick status record that `execution-status` reads. It is not documentation. Write it yourself, without asking the developer, and keep every line short.

- **When a wave is built** (every stage task of the wave is complete), append one line: `W<n> <wave name>: <what the wave achieved, in one sentence>.`
- **When a wave departs from the plan**, append a detour line: `W<n> detour (<tag>): <what happened and why, in one sentence>.` For a detour that belongs to no wave, write `plan detour (<tag>): …`. The tags are:
  - `blocked`: a stop with a cause other than the developer, such as a failed cloud-tracker update or a failed review;
  - `needs you`: a stop that waits for the developer's decision or an owner-run test;
  - `your choice`: the developer chose to run or skip a verify task, leave a close task open, or continue with open spec items;
  - `off plan`: an outcome that differs from the item's done-when, work outside the planned files, or a stage run again.
- **When a stop is resolved**, add `— resolved: <how>` to the end of its line.
- **Keep to two lines per wave.** Use a third line only when the information matters. Do not log task-by-task progress or self-check retries.

## Rules

| ID | Requirement |
| --- | --- |
| E1 | Only one stage is in progress at a time. |
| E2 | A file belongs to no more than one concurrent item in a stage. |
| E3 | Use the planned agent's host identifier or the documented main-thread fallback. |
| E4 | Review every changed file before completion. |
| E5 | Never commit or offer to commit. |
| E6 | Only planned verify and close questions may stop execution. |
| E7 | Review all waves against the plan before final close. |
| E8 | Use item title and description verbatim. |
| E15 | Never create a duplicate item. |
| E16 | Do not complete an item awaiting an owner-run test. |
| E17 | Do not complete a parent while a child is open. |
| E18 | Keep the task source synchronized with completed work. |
| E19 | Write the run log as the "Run log" section says, and never ask the developer about it. |
| E20 | Keep each run log line to one sentence, and no more than two lines per wave unless the information matters. |
| E21 | Answer a status question through `execution-status`, never from memory. |
| E22 | Implement every test per the flow plugin's `references/testing/test-quality.md`, after finding and reading it. |
