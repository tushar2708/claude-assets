# Flow agent routing

Resolve a Flow role to the exact identifier for the active host. A role may appear under either identifier in an existing plan or task.

| Role | Claude Code | Codex |
| --- | --- | --- |
| Documentation author | `flow:docsmith-doc-author` | `docsmith-doc-author` |
| Go engineer | `flow:golang-engineer` | `golang-engineer` |
| Java engineer | `flow:java-engineer` | `java-engineer` |
| Python engineer | `flow:python-engineer` | `python-engineer` |
| TypeScript engineer | `flow:typescript-engineer` | `typescript-engineer` |

In Claude Code, select the exact plugin role in the agent dispatch tool. In Codex, select the bare name from the available custom roles in the subagent dispatch tool. Treat the two identifiers on each row as the same role. Preserve the identifier as written in the plan or task. Resolve it only when dispatching.

If the exact role is unavailable or dispatch rejects it, follow the calling workflow's fallback. A permitted fallback runs in the main thread. Never substitute a different agent. When the workflow requires user input, use `AskUserQuestion` in Claude Code, `request_user_input` in Codex Plan mode when exposed, or a question in chat otherwise.
