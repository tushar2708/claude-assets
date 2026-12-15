# Locating a flow plugin file

Use this when an agent or skill must read a flow plugin file outside its own folder, such as `references/testing/test-quality.md`. Naming the file is not enough. Find it, read it, and stop if you cannot.

## Steps

1. Take the path relative to the flow plugin root, for example `references/testing/test-quality.md`.
2. Try these locations for the harness you run in. Use the first one that holds the file.
   - Claude Code: `${CLAUDE_PLUGIN_ROOT}/<path>`.
   - Claude Code, when that variable is empty: look in each folder `~/.claude/plugins/cache/claude-assets/flow/*/`. The folder names are hashes and several can exist. Use the one that holds the file, and the newest one if more than one does. If the plugin is installed at project scope, look in the project's own plugin folder the same way.
   - Codex: `~/.codex/plugins/cache/claude-assets/flow/<version>/<path>`.
   - A local clone of the claude-assets repo: `$CLAUDE_ASSETS_DIR/plugins/flow/<path>`, or `~/.claude-assets/plugins/flow/<path>` when the variable is unset.
   - Any other harness: find the folder where that harness stores installed plugins, look for a `flow` plugin folder inside it, then look for the path there.
3. Read the whole file before you start the work.
4. If no location holds the file, stop. Tell the user which locations you tried. Never continue without it, and never replace it with your memory of the rules.
