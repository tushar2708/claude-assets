"""Shared builder for the docsmith PostToolUse hook message (wave A4).

Single source of truth for the reminder printed when an edited code file
is mapped to documentation. Consumed by the hidden `hook-check` CLI
subcommand; the generic hook script (scripts/hook/docsmith_hook.py) must
stay stdlib-only and self-contained, so it carries an inlined copy of this
builder — any change here must be mirrored there.
"""

# The fixed protocol body. `<doc path>` is a literal placeholder the agent
# fills in when creating its task — it is NOT interpolated here.
_PROTOCOL = """For each doc, create the task "[docsmith] update <doc path>" (body: edited file + one-line change),
or update that task if it already exists.
Do NOT start these tasks unless the user explicitly asks."""


def build(matched_docs: list[dict], config: dict | None = None) -> str:
    """Render the full hook message for a set of matched docmap entries.

    Args:
        matched_docs: Normalized entries ({path, reason, message}) as
            returned by docmap.find_matching_docs.
        config: Effective docsmith config (accepted for future use; the
            message text is currently config-independent).

    Returns:
        The message text (no trailing newline).
    """
    lines = [
        "DOCSMITH: you edited code that is mapped to documentation.",
        "",
        "Docs mapped to this file:",
    ]
    for entry in matched_docs:
        reason = entry.get("reason") or ""
        suffix = f" ({reason})" if reason else ""
        lines.append(f"  - {entry.get('path', '')}{suffix}")
    lines.append("")
    lines.append(_PROTOCOL)

    custom = [entry for entry in matched_docs if entry.get("message")]
    if custom:
        lines.append("")
        lines.append("--- CUSTOM UPDATE INSTRUCTIONS ---")
        for entry in custom:
            lines.append("")
            lines.append(f"For {entry['path']}:")
            for message_line in str(entry["message"]).split("\n"):
                lines.append(f"  {message_line}")
    return "\n".join(lines)
