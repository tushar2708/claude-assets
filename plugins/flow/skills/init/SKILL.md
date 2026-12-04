---
name: init
disable-model-invocation: true
description: "Initialize Flow onboarding: scaffold or refresh docsmith with the engine either inside the repository or once at user level, create the portable roadmap registry, configure task tracking, and write idempotent agent guidance. Use only when explicitly invoked."
---

# Initialize Flow

Make the current repository flow-ready in one onboarding workflow.

## Unsupported hosts

If the active host is neither Claude Code nor Codex, tell the user this skill has no validated integration there and suggest opening a support ticket at https://github.com/tushar2708/claude-assets/issues/new.

## Host adapters

- **Claude Code:** use `AskUserQuestion`; include the project-level Docsmith PostToolUse hook when selected, in repo-level mode only. In user-level mode no project hook is installed: the `flow` plugin supplies the hook in `hooks/hooks.json`. Claude users invoke `/flow:init` directly; no Claude onboarding manifest is claimed.
- **Codex:** use `request_user_input`; do not claim a Docsmith hook adapter. Use portable pre-commit and Makefile policy instead.
- **Other hosts:** ask concise plain-text questions and use the portable pre-commit and Makefile policy.

## 1. Resolve the repository

Run `git rev-parse --show-toplevel`; if it fails, use the current working directory as `ROOT`. All paths below are relative to `ROOT`.

## 2. Scaffold or refresh Docsmith

The engine creates its own scaffold outputs; never hand-write them.

The Docsmith engine runs in one of two modes. The mode is stored as `engine_mode` in `ROOT/.docsmith/config.json`:

- **`project` (repo-level):** the engine is copied into `ROOT/.docsmith/engine/`, and a hook script into `ROOT/.claude/hooks/`. The repository holds Docsmith's Python code.
- **`user` (user-level):** one engine copy lives at `~/.docsmith/engine/`, with a `docsmith` command at `~/.local/bin/docsmith`. The environment variables `DOCSMITH_HOME` and `DOCSMITH_BIN_DIR` override those two locations. The repository holds no Docsmith Python code: only `config.json`, `docmap.json`, the `Makefile` and pre-commit hooks, and the setup files.

Locate `../docs/scripts/docsmith.py` relative to this skill, and call it `SCAFFOLD`. Always run `scaffold` from `SCAFFOLD`, never from an installed user-level engine: the installed copy has no project templates, so the engine refuses to run these commands from it.

1. Detect an existing documentation tree (`ROOT/docs/` or Markdown files with YAML frontmatter). Use `--adopt` for an initial scaffold when either exists.
2. **Choose the mode.**
   - If `ROOT/.docsmith/config.json` exists, read its `engine_mode`; a missing key means `project`. Use that mode and do not ask. Moving an install from one mode to the other is not supported here; tell the developer if they ask.
   - Otherwise ask one single-select question, "Where should Docsmith live?", with these options and previews:
     - "Repo-level": preview `repo gets: .docsmith/engine/ (Python), .claude/hooks/docsmith_hook.py, config, Makefile, pre-commit` and `works for everyone who clones the repo`.
     - "User-level": preview `~/.docsmith/engine/ (one copy for all repos)`, `~/.local/bin/docsmith (command)`, `repo gets: config, Makefile, pre-commit, no Docsmith Python code`, and `hooks and make targets skip with a warning when docsmith is missing`.
3. **User-level only: check the existing install.** Run `uv run "$SCAFFOLD" --json scaffold --user-status`. It writes nothing. Read `state`, `installed_engine_version`, `shipped_engine_version`, `missing`, `extra`, `differs`, and `shim.state` from the JSON, and act on `state`:

   | `state` | Action |
   | --- | --- |
   | `absent` | Ask "Install Docsmith at user level?", and say that it writes `~/.docsmith/engine/` and `~/.local/bin/docsmith`. On yes, run `uv run "$SCAFFOLD" scaffold --sync-user-engine` and report its output. On no, stop and offer repo-level mode. |
   | `current` | Say the install is current. Change nothing. |
   | `outdated` | Show both engine versions and list the `missing`, `extra` and `differs` files. Ask "Update" or "Keep the installed engine". On Update, run `--sync-user-engine`. On Keep, continue and record it in the report. |
   | `broken` | List the missing files. Ask "Repair". On yes, run `--sync-user-engine`. On no, stop. |

   A `shim.state` of `foreign` means a file that Docsmith did not write is at the shim path: the sync leaves it alone. Report its path, and tell the developer to run the engine as `uv run ~/.docsmith/engine/docsmith.py`. Report the sync's notice when the shim directory is not on `PATH`.
4. Ask two separate questions:
   - One confirmation for the complete setup. Ask a follow-up only when the user requests customization; the other components default to included.
   - One single-select question, "Wire up the documentation site?", with these options and previews:
     - "Wire up the site": preview `enables the mkdocs doc site`, `repo gets: .docsmith/site-requirements.txt and a doc-site venv at .docsmith/site/.venv (mkdocs and its plugins, needs network)`, and `a docsmith-collect-render pre-commit hook`.
     - "No site": preview `site disabled: no mkdocs install, no site venv, no collect-render hook`.

   Take `site_enabled` from this question only. Never infer it from the setup confirmation, from the engine mode, or from a default. If the question gets no answer, ask it again; do not scaffold.
5. Write `/tmp/docsmith-scaffold-answers.json` with `profile: "full"`, `site_enabled` set to the answer from step 4 (`true` only when the user chose "Wire up the site"), `wire_precommit: true`, and `install_hook: true` only for Claude Code in `project` mode. User-level mode, Codex and fallback hosts use `install_hook: false`.
6. Run `uv run "$SCAFFOLD" scaffold --project-root "$ROOT" --non-interactive --answers /tmp/docsmith-scaffold-answers.json`, plus the flags that apply:
   - New install: add `--engine-mode user` for user-level mode, and `--adopt` when step 1 found a documentation tree.
   - Existing `project` install: add `--sync-engine`, which refreshes only the vendored engine and leaves `config.json` and the project files as they are. Tell the developer that `/flow:update` brings those up to date too.
   - Existing `user` install: add no flag and skip this scaffold run. Step 3 already refreshed or kept the engine, and a scaffold run would refresh it against the developer's choice. Tell the developer that `/flow:update` stamps the engine version and brings the project files up to date.
   - Add `--force` only after explicit user approval.
7. Report the engine's written, skipped, and notice output. Then run the bootstrap immediately with `bash "$ROOT/.docsmith/setup.sh"`. It installs uv if missing and installs pre-commit with its git hook. Only when the site is enabled does it also create the doc-site venv at `.docsmith/site/.venv` and install `.docsmith/site-requirements.txt` (mkdocs, its plugins, and their dependencies); when the site is not enabled, the engine writes no `site-requirements.txt` and the script skips the venv. Report its full output. A non-zero exit stops init and is reported as a failure. Afterward, `make validate` is available. `make docs-build` and `make docs-serve` need the doc-site venv, so they work only when the site is enabled.

## 3. Initialize the shared roadmap and local tracker

Read `../../assets/tracking/README.md` before editing `roadmap.md`.

1. Select exactly one local tracker: Claude Code defaults to `claude-tasks` with location `Claude Code session` and integration `native TaskCreate/TaskUpdate`; Codex defaults to `todo-file` with location `docs/tasks/` and integration `filesystem`. On another host, ask the user to select a supported local tracker.
2. If `ROOT/roadmap.md` is absent, copy the shared template at `../../assets/roadmap/roadmap.md`, replacing `{{LOCAL_TOOL}}`, `{{LOCAL_LOCATION}}`, and `{{LOCAL_INTEGRATION}}` with the selected values.
3. If `ROOT/roadmap.md` exists, preserve all existing Epic sections and rows. Add the missing `## Task Tracking` heading and its exact table header only when absent. Add one local declaration row only when none exists; never infer or add cloud trackers from available tools.
4. Keep the tracking table columns exactly `Scope`, `Tool`, `Location`, and `Integration`. Optional cloud declarations use the same table and follow `assets/tracking/README.md`.
5. Retain the template's `## Epic:` and table format for new Epics. `roadmap.md` remains the cross-tracker Epic and Story index.

## 4. Write portable agent guidance idempotently

Write the Flow block between these exact markers, replacing only marker contents on repeat runs:

```markdown
<!-- BEGIN flow:pattern -->
This repository follows the Flow development workflow.
`grill` → `spec` → `plan-it` → `make-tasks` → `execute` → `review`.
Use `/flow:init` for onboarding, `/flow:add-to-roadmap` for tracked work, and `/flow:sync-issues` for reconciliation.
Use `/flow:write-doc`, `/flow:write-adr`, `/flow:write-prd`, and `/flow:update-docs` for documentation.
Documentation authoring uses the configured documentation-author role; never use a generic writer when that role is available.
When you ask the user a question with `AskUserQuestion` in Claude Code, always give every option of a single-select question a `preview`: a few short lines that show what choosing it does, with any detail that does not fit in the question. The user can then add notes to the option they pick instead of choosing "Other". Read those notes as part of the answer. If an "Other" answer clearly refers to one of your options, treat it as that option plus a note. A multi-select question cannot have previews: keep its descriptions short and give the detail in your message.
<!-- END flow:pattern -->
```

Handle `AGENTS.md` and `CLAUDE.md` as follows:

| Starting state | Action |
| --- | --- |
| Neither exists | Create `AGENTS.md` with the block; create no `CLAUDE.md`. |
| AGENTS.md regular; CLAUDE.md absent | Update AGENTS.md block; create nothing else. |
| CLAUDE.md resolves to AGENTS.md | Update AGENTS.md block; preserve link. |
| CLAUDE.md links to missing AGENTS.md | Create AGENTS.md block; preserve link. |
| AGENTS.md links to CLAUDE.md | Update the real CLAUDE.md block; preserve links. |
| CLAUDE.md regular; AGENTS.md absent | Update CLAUDE.md block; create nothing else. |
| Both regular files | Ask whether to update both or AGENTS.md only; never overwrite either outside its markers. |
| CLAUDE.md resolves elsewhere | Ask before modifying either file. |

Never create a `CLAUDE.md` file or a symlink between `AGENTS.md` and `CLAUDE.md`. Only preserve a link that already exists.

## 5. Validate and report

Run `validate` unscoped and print its full output: `uv run "$ROOT/.docsmith/engine/docsmith.py" --project-root "$ROOT" validate` in `project` mode, and `uv run "$HOME/.docsmith/engine/docsmith.py" --project-root "$ROOT" validate` in `user` mode, with `$DOCSMITH_HOME/engine` instead when that variable is set. Do not rely on the `docsmith` shim here: its directory may not be on `PATH` yet. A repository is flow-ready only when it reports `FAILURES: 0`; otherwise report findings and direct the user to `fix-findings`. State the Docsmith action and engine mode, the user-level install state and what was done to it (user-level mode only), selected local tracker, whether roadmap was created or preserved, and the guidance file action.
