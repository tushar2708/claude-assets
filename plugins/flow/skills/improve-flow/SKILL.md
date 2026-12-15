---
name: improve-flow
disable-model-invocation: true
description: "Improve the flow plugin's own agents, skills, hooks and references at their source. Find the local claude-assets clone. Explain how flow is laid out. Edit files after approval. Turn a failure into a lasting fix. Use only when explicitly invoked."
---

# Improve Flow

Change the flow plugin at its source, so a failure does not repeat.

## Unsupported hosts

This skill supports Claude Code and Codex only. On any other host, tell the user it has no validated integration. Suggest a support ticket at https://github.com/tushar2708/claude-assets/issues/new.

## Host adapters

- **Claude Code:** use `AskUserQuestion`.
- **Codex:** use `request_user_input`.
- **Other hosts:** ask concise plain-text questions.

## Rules

1. Edit only the source clone. Never edit an installed copy of the plugin.
2. Never hardcode a clone path. Find it with step 1.
3. Explain why the failure happened and how the change fixes it. Then wait for approval.
4. Change a rule only when the developer says so. A fix never weakens a rule.
5. Never work around a hook. Take a hook conflict to the developer.
6. Never add a hook unasked. List the hook and wait for the decision.
7. Search the plugin for an existing rule before adding one. Never duplicate a rule.
8. Keep flow generic. Project-specific facts belong in that project's own files.
9. Touch only the files the change needs. Leave other uncommitted changes alone.
10. Never commit. Never run `install.sh`.
11. Write every new sentence in under 15 words. Table cells count.
12. Never add a test that verifies skill content.
13. Never add a `version` field to any manifest.

## 1. Find the clone

Use the first location that holds `plugins/flow/plugin.json`.

1. The git root of the working directory: `git rev-parse --show-toplevel`.
2. `$CLAUDE_ASSETS_DIR`, when it is set.
3. `~/.claude-assets`.
4. None of these: ask the developer for the clone path.

Then run `git -C <clone> status --short`. Tell the developer what is already uncommitted.

When the clone is `$CLAUDE_ASSETS_DIR` or `~/.claude-assets`, warn the developer. The next `install.sh` run force-resets that clone and deletes uncommitted files.

## 2. Give the overview

Do this when the developer names no target. Read `plugins/flow/README.md` in the clone, then list its folders.

Flow's workflow runs in this order: `grill`, `spec`, `plan-it`, `make-tasks`, `execute`, `review`. Explain it in bullets. Then show where each part lives:

| Part | Where | Edit it to |
|---|---|---|
| Agent | `agents/<name>.md` | Change the rules an agent follows |
| Skill | `skills/<name>/SKILL.md` | Change a skill's steps or rules |
| Skill detail | `skills/<name>/references/` | Change what one skill reads |
| Shared file | `references/` | Change what several agents and skills read |
| Hook | `hooks/hooks.json` and its scripts | Change what runs on a tool event |
| Agent table | `skills/plan-it/references/wave-model.md` | Change which agent a task gets |
| Overview | `README.md` | Keep the agent, skill and hook tables true |

Then ask what to improve.

## 3. Improve a part

1. Ask what to improve, unless the developer already said.
2. Read the target file in full.
3. Search the clone for its name and rule ids. Read each hit.
4. Explain why it falls short and how your edit fixes it. Show the old and new text.
5. Wait for approval. Never batch unrelated changes.
6. Make the smallest edit that works.
7. Update every place that lists it: README tables, the agent table, rule tables.
8. Re-read each changed file. Check each new sentence for length.
9. Report the changed files. Say they are uncommitted and not installed.

## 4. Capture a fix after a failure

Use this when an agent, skill or hook failed in a session.

1. Collect the evidence: what failed, what was running, which rule should have stopped it.
2. Take it from the conversation first. Ask only for what is missing.
3. Classify the cause:
   - **Missing rule:** no file states it. Add it.
   - **Ignored rule:** a file states it and it was missed. Make it sharper and checkable.
   - **Wrong place:** the rule sits where nobody reads it. Move it to where it is read.
   - **Conflict:** two rules disagree. Ask the developer which one wins.
   - **Hook gap:** nothing blocks the failure mechanically. List a hook for the developer to decide.
4. Search the plugin for an existing rule on the cause.
5. Go on with steps 4 to 9 of "Improve a part".

## Shipping

The developer ships the change. Never do it for them.

1. Commit and push to `main`. The installer pulls from the remote.
2. Run `bash install.sh --claude`, or `--codex`.
3. Run `/reload-plugins` in Claude Code, or start a new Codex session.
