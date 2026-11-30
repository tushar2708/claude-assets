---
name: five-whys
description: Root-cause a failure, incident, bug or regression with an evidence-backed 5 Whys (5Y) analysis. Use whenever the user asks for 5 Whys, 5Y, 3 whys, RCA, root cause, a post-mortem, or "why did this fail/happen/break", even if they do not name the method. Every why is a fresh investigation, never a summary of the context.
---

# Five Whys

## Unsupported hosts

If the active host is neither Claude Code nor Codex, tell the user this skill has no validated integration there and suggest opening a support ticket at https://github.com/tushar2708/claude-assets/issues/new.

## What the user is asking for

A 5Y analysis is an investigation. It is not a summary of what the conversation already holds.

- What you already know is a lead. It is never an answer.
- Every why is a claim. Each claim needs evidence you gathered or re-checked in this turn.
- When you reach a new why, stop. Go back to the system and investigate that why.
- A chain built from memory and plausible guesses looks finished, but it names the wrong cause. The fix then misses.
- Real engineers work this way. They often find that a cause is not yet analyzed, and that the analysis is incomplete. They go back and do more analysis. Do the same.

Redact every secret before you show a command, an output or an artifact: write `<REDACTED>` in its place.
Change no code, config or infrastructure during the analysis. Propose changes at the end.

## Where the result goes

The result goes in the chat. It never goes in a file.

- You may create temporary files for the analysis: a probe script, a reproduction, a scratch note, a captured log. Keep them in the session scratchpad or a temp folder, not in the project. Delete them or name them in the report when you finish.
- The final report is written in the chat, in full. Do not save it to a markdown file, a doc, a task file or any other file.
- Do not end with "the report is saved at ...". A path is not a result. The user reads the chat.
- State each why in the chat as you reach it, with its evidence. State in the chat when you go back to an earlier why. The user then follows the investigation as it happens.

## Method

1. **State the problem.** Write one sentence: the exact symptom, where it happened, and when. Find the facts yourself from logs, code, commands and cloud state. Ask the user only for decisions, through the question tool of the host.
2. **List candidate causes for the current why.** Write 2 to 5 falsifiable hypotheses: "If X is the cause, then Y shows up in Z." A hypothesis with no prediction is a vibe. Drop it or sharpen it.
3. **Investigate every candidate.** Read code, logs, config, history and live state. Run the commands that prove or refute each one. Use `/flow:diagnosing-bugs` when the cause needs a reproduction or a tight feedback loop. Use sub-agents for independent candidates. Mark each candidate:
   - **Confirmed**: evidence supports it.
   - **Refuted**: evidence rules it out.
   - **Open**: you could not verify it. State what is missing.
4. **Pick the next why from the confirmed causes only.** Choose the cause with the largest effect on the symptom. Break a tie by evidence strength, then by what the team controls, then by cost to verify. Keep the other confirmed causes as open branches.
5. **Never repeat.** If a why restates the one above it, you are in a loop. Restart from another angle: materials, methods, machines, then the system that lets people err.
6. **Check upward.** Read the chain from the last why back to the symptom, with "therefore" between links. A link that fails is a guess. Investigate it again.
7. **Go back when the analysis is incomplete.** Reopen an earlier why when:
   - a confirmed cause does not fully explain the symptom;
   - two causes interact;
   - you dismissed a candidate with no evidence;
   - you wrote a why from memory, not from a check;
   - a new fact contradicts an earlier link.

   Add the branch, investigate it, and say in the report what you reopened and why. The analysis is not complete while a branch stays Open without a stated reason.
8. **Cover three layers at least.**
   - **Trigger**: the technical cause, with evidence.
   - **Enablement**: why the defect was possible. Look for a missing, wrong or ignored standard, check or design rule.
   - **Detection**: why nothing caught it earlier. Look at tests, validation, alerts and review.

   Five is a guideline. Go deeper than five when the stop rule is not met. Stop earlier when it is.
9. **Stop rule.** Stop at a cause that the team owns and that, once changed, permanently prevents the symptom. Do not stop at a person, "be more careful", or "raise awareness". Ask which system condition allowed the error. Do not go on to causes outside the team's control.

## Report

Write the whole report in the chat. Do not write it to a file, and do not give a path in place of it. Use bullets, in this order:

- **Problem**: the one-sentence symptom.
- **Chain**: for each why, the claim, the evidence (command and output, `file:line`, or log line), and the status.
- **Reopened**: each earlier why you went back to, and what it changed.
- **Branches not followed**: each one, with the evidence that closed it or the reason it stayed open.
- **Root cause**: one sentence. Label it as the chosen stopping point, not as the only cause.
- **Contributing factors**: causes that mattered but are not the root cause.
- **Corrective actions**: each action with its kind: fix, prevent or detect. Every chain needs at least one prevent or detect action that is automated, such as a test, a check or a standard. A reminder does not count. Leave the owner to the user.
- **Not verified**: anything you could not check.

## Check before you report

- Every why has evidence from this turn.
- No why rests on "likely", "probably" or "should".
- No two whys say the same thing in other words.
- Every dropped candidate has evidence that refutes it.
- A detection why exists.
- The last why is a system condition, not a person.
- The full report is in the chat, and no result sits only in a file.

The sources behind these rules are in `references/sources.md`.
