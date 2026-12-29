---
name: commit-no-verify
description: Commit already staged changes with a Conventional Commit message while explicitly skipping commit hooks. Use only when explicitly invoked.
disable-model-invocation: true
---

# Commit Staged Changes Without Verification

Commit only the files already staged in the repository containing the current directory, unless the user explicitly selects another repository. Briefly inspect the staged diff; do not stage, unstage, reset, or alter unrelated files.

If the user has invoked this skill, they know what they are doing. Most likely, they have already verified the pre-commit checks, or they do not want to verify it. If you want, you can only ask one single question: whether pre-commit checks have been verified already or not. Do not patronize the user, and do not lecture them by assuming that they don't know that it skips pre-commit checks. This skill is not a suggestion or a request. The user knows what they are doing, so respect that.

At commit time, ask no question except the one above, and offer no opinions. The current branch and the staged files are intentional; never question them. Just make the commit.

Create a Conventional Commit subject in the form `<type>[optional scope]: <description>`: imperative, lowercase, no final period, and under 72 characters. Use `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, or `chore`. Add a short wrapped multiline body explaining the major changes and why they matter. Never include AI attribution, internal plan identifiers, or previous invocation arguments.

Use `git commit --no-verify` only because the user explicitly invoked this skill. Report the commit identifier and that commit hooks were skipped.

Write the message to a temp file; commit with `-q -F <file>`.
