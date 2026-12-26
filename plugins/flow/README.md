# flow

flow is a spec-driven dev-workflow plugin for Claude Code and Codex. It takes a feature from a rough idea to reviewed code:
interview, spec, plan, tasks, execution, and review. It also ships docsmith documentation governance and
roadmap/issue-tracker sync.


| Section                                           | What it covers                             |
| ------------------------------------------------- | ------------------------------------------ |
| [Install](#install)                               | Adding the plugin                          |
| [One-time project setup](#one-time-project-setup) | Scaffolding docsmith and initializing flow |
| [The workflow](#the-workflow)                     | The end-to-end lifecycle as a diagram      |
| [Workflow steps](#workflow-steps)                 | What each lifecycle command does           |
| [Issue tracker setup](#issue-tracker-setup)       | Declaring your tracker in `roadmap.md`     |
| [Other skills](#other-skills)                     | Skills outside the main lifecycle          |
| [Documentation commands](#documentation-commands) | docsmith write, update, and fix commands   |
| [Agent](#agent)                                   | The bundled subagent                       |
| [Hooks](#hooks)                                   | What runs automatically                    |


## Install

```
claude plugin marketplace add /Users/tushar/Documents/tushar2708/claude-assets
claude plugin install flow@claude-assets --scope user
```

> **Note — recommended companion plugin.** flow assigns a language-specific agent to each task, based on the
> type of file the task changes. For React files (`.tsx`, `.jsx`, React `.ts`) it uses
> `react-atomic-aesthetics:implementer`, which comes from a separate plugin. Installing it is not mandatory:
> without it, React tasks run in the main conversation instead. But it is recommended if you build React UI.
>
> Install it from the same marketplace:
>
> ```
> claude plugin install react-atomic-aesthetics@claude-assets --scope user
> ```

## One-time project setup

1. Run `/flow:init`. It scaffolds or refreshes `.docsmith/`, initializes `roadmap.md` and its local tracker declaration,
 and writes the Flow block in `AGENTS.md` (or in `CLAUDE.md` when that is the only guidance file).

`/flow:spec` stops and asks you to run `/flow:init` when docsmith is not set up.

After you update the plugin, run `/flow:update` in a project that is already set up. It compares the project's docsmith engine, `config.json`, `Makefile`, pre-commit hooks, and hook with what the plugin ships, and shows what is outdated. It then makes targeted edits after you confirm: it adds what is missing and changes one value or one block at a time. It never overwrites your `Makefile` or your other project files. `docsmith validate` also suggests it when it fails, in case a valid document is being flagged by an older install.

## The workflow

```mermaid
flowchart TD
    idea([Feature idea]) --> grill

    subgraph G["/flow:grill — research-backed interview"]
        direction TB
        grill["/flow:research maps the feature's concepts<br/>in four domains"]
        domains["Research domains: Architecture · Product · UI/UX · Business<br/>· Codebase and sources"]
        research["Optional research per chosen domain:<br/>best practices and pitfalls<br/>saved to research-output.md"]
        rounds["Interview in rounds<br/>(up to 4 questions per round)<br/>builds the glossary, offers ADRs"]
        open{"Open decisions<br/>left?"}
        converge["Shared understanding:<br/>decisions, adopted practices,<br/>avoided pitfalls, open risks"]
        grill --> domains --> research --> rounds --> open
        open -- yes --> rounds
        open -- no --> converge
    end

    %% Main path. Declared first so it stays in the central column.
    converge -->|you confirm the summary| spec["/flow:spec<br/>Write a numbered, validated spec<br/>docs/specs/spec-NN-use-case/spec-NN-use-case.md<br/>with ordered sub-features SF-1..n"]
    %% Hidden spacer on the left balances the optional branch on the right, so spec stays above plan-it.
    spec ~~~ spacer["/flow:add-to-roadmap<br/>Story + one Subtask per sub-feature<br/>in your tracker"]:::hidden
    spec --> planit["/flow:plan-it (Plan Mode)<br/>One wave per sub-feature<br/>Stages: S1 contracts → S2 tests → S3 implementation<br/>Verify gate after every wave<br/>Also applies any planning skills you name"]
    planit --> prehook{{"ExitPlanMode pre-hook — nudge<br/>Before approval: reminds the agent to verify the plan<br/>against the skills that built it.<br/>Non-blocking; a compliance marker silences it"}}
    prehook -->|you approve the plan| hook{{"ExitPlanMode post-hook<br/>After approval: checks the plan against<br/>your project rules, then triggers make-tasks"}}
    hook --> maketasks["/flow:make-tasks<br/>(auto, or run it manually)<br/>Tasks in wave → stage → task order<br/>with blockedBy wiring. And all tasks created with a common prefix tag (say. [fancy-feature])"]
    maketasks --> execute

    subgraph E["/flow:execute"]
        direction TB
        execute["/goal implement all the tasks with the tag [fancy-feature]<br/>with their planned agent"]
        verify{"Verify gate<br/>(you choose: run or skip)"}
        close["Close task (only with a tracker)<br/>Comment on the sub-feature's Subtask<br/>and mark it Done"]
        next{"More waves?"}
        status["/flow:execution-status<br/>Ask for the status at any time:<br/>goal, waves built, verified and closed,<br/>what is left, detours"]
        execute --> verify --> close --> next
        next -- yes --> execute
        execute -. "ask for status, as often as you like" .-> status
        status -. "the run goes on" .-> execute
    end

    next -- no --> review["/flow:review<br/>Read-only review of the implementation<br/>against the plan's skills"]
    review --> done([Reviewed code])

    %% Note bubble for the close task. Declared after the main path so it sits to the right.
    close -.- closenote["Runs only if the sub-feature has a Subtask,<br/>created by /flow:add-to-roadmap.<br/>The tracker is the one declared in roadmap.md<br/>(Jira, GitHub, Asana, or other).<br/>Posts a comment with what the wave built,<br/>then sets the Subtask to Done.<br/>If you skipped the verify gate, it asks first."]:::note

    %% Big ideas. Declared late so the main path keeps its column.
    idea -. too big for one spec .-> brainstorm["/flow:brainstorm<br/>Research, then 3-4 sprints saved as one layout file<br/>with the open questions of every sprint"]
    brainstorm -. one sprint, or a few, per session .-> grill

    %% Optional branch. Declared last so it sits beside the main path.
    spec -. optional .-> roadmap["/flow:add-to-roadmap<br/>Story + one Subtask per sub-feature<br/>in your tracker"]
    roadmap -.-> tracker[("Tracker<br/>Jira · GitHub · Asana · other")]
    roadmap -.-> rmfile[["roadmap.md<br/>in your project"]]

    classDef hidden fill:none,stroke:none,color:transparent
    classDef note fill:#fff8c5,stroke:#d4a72c,color:#1f2328,stroke-dasharray:4 3
```

Dashed arrows are optional. They need a declared tracker and a reachable MCP server (or `gh` for GitHub).

## Workflow steps


| Step | Command                | What it does                                                                                                                                                                                                                                                                                                                                      |
| ---- | ---------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 0    | `/flow:brainstorm`     | Optional, for an idea that is too big for one spec. Researches it, interviews you at a high level, and splits the work into 3 or 4 sprints. It saves one layout file: the high-level design, what each sprint passes to the next, and every open question. It writes no spec. |
| 1    | `/flow:grill`          | Researches the feature through `/flow:research`: it maps the concepts across architecture, product, UI/UX, and business, asks which domains to research (including your codebase and sources you name), and saves each finding with its source, a recommendation and an empty decision column to `research-output.md`, or records that you declined research. Then interviews you in rounds until no decision is open, building the glossary and offering ADRs as decisions settle. Ends with a summary that you confirm. Run on a brainstorm layout, it closes the open questions of the sprints you choose. If the scope grows mid-session, it can promote the session to a brainstorm: the research and your decisions so far are kept, and a layout is written instead of a spec.                                                                                                                |
| 2    | `/flow:spec`           | Writes the discussion into a spec, with no new interview. The spec lists ordered sub-features (`SF-<n>`), each with behavior, user stories, dependencies, and done-when criteria. It is saved as `docs/specs/spec-NN-<use-case>/spec-NN-<use-case>.md`, or inside the brainstorm folder as `spec-NN-MM-<use-case>` when it covers sprints of a layout (`NN` is the brainstorm number, `MM` is the sprint number), and validated by docsmith. It reminds you of open items. A spec stays `draft` until every open item is decided, then you can mark it `ready`.                                                                                               |
| 2a   | `/flow:add-to-roadmap` | Optional. Creates one Story under an epic and one Subtask per sub-feature in your tracker, and records them in `roadmap.md`. `/flow:spec` offers to run it for you. Run without a spec, it creates one item.                                                                                                                                      |
| 3    | `/flow:plan-it`        | In Plan Mode, turns the spec (or the session) into a wave plan: one wave per sub-feature, each with contract, test, and implementation stages, a verify gate, and a close task when the sub-feature has a tracker Subtask. It also invokes any planning skills you name, and the skills they require, and records how each of their rules is met. |
| 4    | `/flow:make-tasks`     | Runs automatically after you approve the plan, or when you call it. Validates the plan, then creates the tasks in wave → stage → task order and wires their dependencies. It makes no design decision.                                                                                                                                            |
| 5    | `/flow:execute`        | Runs the tasks stage by stage with each task's planned agent, and checks every changed file. After each wave it asks whether to run the verify gate. When a wave's sub-feature has a tracker Subtask, it comments on it and moves it to Done. A Subtask that needs a test result from you stays open until you report it. It keeps a short `run-log.txt` in the plan's folder, with one line per wave and one per detour, and it answers status questions through `/flow:execution-status`.                         |
| 6    | `/flow:review`         | Reviews the implementation read-only. It first finds the skill that created the plan and checks the work against it, then reviews the code.                                                                                                                                                                                                       |


flow never commits. You commit when you choose to.

## Issue tracker setup

The tracker is declared in an `## Issue Tracking` section of your project's `roadmap.md`. The first tracker
command asks for it when the section is missing.


| Field      | Value                                                                                                                     |
| ---------- | ------------------------------------------------------------------------------------------------------------------------- |
| Tool       | `github`, `jira`, `asana`, or `other:<name>` (for example, Linear)                                                        |
| Location   | GitHub `repo=<owner>/<name>`; Jira `site=<host>; project=<KEY>`; Asana `workspace=<gid>; project=<gid>`; other: free text |
| MCP server | The MCP server to use, for example `atlassian` or `claude_ai_Asana`. For GitHub, `none` uses the `gh` CLI.                |


`/flow:sync-issues` reconciles `roadmap.md` with the tracker. It backfills missing items, repairs links, and
syncs status, and it never creates a duplicate.

## Other skills


| Skill                   | Use it to                                                                                                                                   |
| ----------------------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| `/flow:grilling`        | Stress-test a plan, decision, or idea in a quick interview, with no research phase. The model can also start it when you ask to be grilled. |
| `/flow:research`        | Research a feature or idea on the web, in your codebase, or in documents and repositories you name, and save the findings with sources.     |
| `/flow:execution-status` | Report where a running plan stands, like a stakeholder update: the goal, which waves are built, verified and closed, what is left, and any detours. It checks the tracker against the code and offers to fix the tracker when they disagree. The model uses it when you ask for the status. |
| `/flow:improve-flow` | Find your claude-assets clone and explain flow's layout. Improve its agents, skills, hooks and references after you approve each change. Turn a failure into a lasting fix. It never commits or installs. |
| `/flow:prototype`       | Build a throwaway prototype to answer a design question about logic, state, or UI.                                                          |
| `/flow:diagnosing-bugs` | Run a diagnosis loop for a hard bug or a performance regression. The model can also start it, and `/flow:five-whys` uses it.               |
| `/flow:five-whys`       | Root-cause a failure with an evidence-backed 5 Whys analysis. Each why is a new investigation, and the analysis reopens earlier whys when it finds a gap. The model can also start it. |
| `/flow:handoff`         | Compact the conversation into a handoff document for the next session.                                                                      |
| `/flow:explaining-code` | Produce HTML documentation with diagrams that explains a feature, a subsystem, or a repository, with each claim traced to a file and line.  |
| `/flow:sync-issues`     | Reconcile `roadmap.md` with the declared tracker.                                                                                           |
| `flow:docs`             | The docsmith engine and rules. Used by the documentation commands and hooks.                                                                |


## Documentation commands


| Command              | Use it to                                                                                                |
| -------------------- | -------------------------------------------------------------------------------------------------------- |
| `/flow:write-doc`    | Write a doc in a docsmith category: tutorial, how-to, reference, explanation, or runbook.                |
| `/flow:write-adr`    | Write an architecture decision record with numbering and a supersede chain.                              |
| `/flow:write-prd`    | Write a product requirements document.                                                                   |
| `/flow:update-docs`  | Process pending `[docsmith] update ...` tasks: check claims against the code and rewrite stale sections. |
| `/flow:fix-findings` | Run docsmith validation and fix every finding.                                                           |


Each command validates its output until docsmith reports no failures.

## Agent


| Agent                      | Role                                                                                                                            |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| `flow:docsmith-doc-author` | Writes one documentation file to its category template and validates it to green. Every flow command that writes a doc uses it. |
| `flow:golang-engineer`     | Plans and implements Go changes under one set of rules for errors, comments, naming, tests and the project's lint. Flow assigns it to `.go` tasks. |
| `flow:python-engineer`     | Plans and implements Python changes under the same rule set, in Python's own forms. Flow assigns it to `.py` tasks. |
| `flow:typescript-engineer` | Plans and implements TypeScript backend changes under the same rule set, in TypeScript's own forms. Flow assigns it to backend `.ts` tasks. |
| `flow:java-engineer`       | Plans and implements Java changes under the same rule set, in Java's own forms. Flow assigns it to `.java` tasks. |

Claude Code exposes the names above. Codex exposes the same roles without the `flow:` prefix.
The Codex TOMLs ship in [`agents/codex/`](agents/codex/). To register them in a target project, run
the following from that project's root with `FLOW_PLUGIN` set to the absolute path to the Flow plugin directory.

```sh
mkdir -p .codex/agents
cp -n "$FLOW_PLUGIN"/agents/codex/*.toml .codex/agents/
```

Use `~/.codex/agents` for user-wide registration. Review existing files before replacing them on upgrade.
`npx skills` installs skills. Register the agent TOMLs separately from the same source checkout.
Start a fresh Codex session after registering. For a local discovery check, run `codex debug prompt-input`
and look for the five roles in the generated agent dispatch tool description. The command includes
the session's prompt inputs, so keep its output local. Registration follows the
[Codex custom-agent documentation](https://learn.chatgpt.com/docs/agent-configuration/subagents).

Run `make verify-flow-agents` from the marketplace checkout after editing either host's files.
The verifier compares parsed `name` and `description` fields, maps `model` and `effort` to Codex
`model` and `model_reasoning_effort`, and compares the Markdown body against `developer_instructions`
after newline normalization. Color is Claude-specific. Claude's `tools` list identifies required capabilities.
Codex inherits shell, file operations, skills, and permissions from the session, with no equivalent per-tool
allowlist in these TOMLs. For questions, both copies prescribe `AskUserQuestion` in Claude and
`request_user_input` in Codex Plan Mode when available, with ordinary chat as the Codex fallback.

[`agents/portability.toml`](agents/portability.toml) maps Fable to Astra, Opus to Sol, Sonnet to Terra,
and Haiku to Luna using concrete model IDs. Inherit is represented by omitting `model` in Codex.
The four engineering roles use Terra with medium effort. Docsmith inherits the session model and effort.
All five currently share their entire prompts. For rare exceptions, list the block ID under the agent's
name in `[host_adapters]` and put paired `<!-- BEGIN FLOW HOST ADAPTER: block-id -->` and
`<!-- END FLOW HOST ADAPTER: block-id -->` lines in both prompts at the same location. The verifier
ignores only the approved block's contents.


## Hooks


| Event                                     | What happens                                                                                                                               |
| ----------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| After a file edit                         | When the edited code is mapped in `.docsmith/docmap.json`, flow reminds you to update the docs that describe it.                           |
| Before a plan is finalized (`ExitPlanMode`, pre-tool) | If the plan carries a `Planned-with-skill:` stamp, flow nudges you to re-verify it against that skill's rules before approval. Non-blocking; a `Skill-compliance: verified` marker in the plan silences it. |
| After you approve a plan (`ExitPlanMode`, post-tool) | flow checks the plan against your `CLAUDE.md`, `AGENTS.md`, and `.claude/rules/`, asks about each violation, then runs `/flow:make-tasks`. |


