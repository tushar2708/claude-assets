# The fifteen gates

Phase 7 runs these gates one at a time, each as its own sub-task. A gate that fails sends you back to fix the document, after which you re-run that gate. You present nothing until all fifteen pass.

The gates are mechanical on purpose. They catch the failures that judgment alone misses once a document is long. Gates 7.1 to 7.8 and 7.15 are commands. Gates 7.9 to 7.14 are read-and-judge, and each one says what to look at.

Set `DOCS` to the folder (or file) you are checking, e.g. `DOCS=docs/<topic>`.

## Gate 7.1: Verification

Every factual sentence maps to a `claim → source symbol` row in your Verification Log, and every citation is a symbol, never a line number.

- Walk the document section by section. For each sentence that states how the system behaves, point to its Verification Log row.
- A sentence with no row is either unverified (go read the code and verify, or cut it) or it is genuinely non-factual (an analogy, clearly tagged).
- Every citation is `file:class/struct:function/method`. A bare file, a line number (`:40`, `L40`), or a minified identifier (`q58`, `a$b`) fails, unless the project is in source-free mode, in which case there must be no citation at all.

```bash
# no line-number citations anywhere (fails on foo.go:40, foo.go:L40, .py:12 etc.)
grep -rnE '[A-Za-z0-9_./-]+\.(go|py|ts|js|java|rb|rs|c|cpp|h|yaml|yml|json|tf|html):[0-9]+' "$DOCS" | grep -viE 'https?:|viewBox|aria'
```

**Pass:** no factual sentence lacks a source; no citation is a line number or a minified identifier (or, in source-free mode, there are no citations).

## Gate 7.2: Vagueness

No filler adjective and no hand-wave stands in for a concrete value.

```bash
grep -rniE "\b(lightly|roughly|basically|simply|somewhat|a bit|sort of|kind of|genuinely|essentially|effectively|powerful|magic|seamless|robust|good|nice|clean|where to start|and so on|under the hood|additionally|moreover|furthermore|crucial|pivotal|vital|significant|leverage|utilize|comprehensive|holistic|delve|landscape|tapestry|testament|showcases?|showcasing|underscores?|underscoring|fosters?|fostering|enduring|invaluable|in order to)\b" "$DOCS" \
  | grep -viE "navcard|aria-label|<title>|class="
```

Ignore a hit that sits inside `<code>`, `<pre>`, or a class or attribute name. Those are code, not prose.

The word list goes stale. Every model generation changes which words it reaches for, so re-check the list against `prose-register.md` when a new model writes most of the text. The specificity test in that file does not go stale, and it is the real check.

**Pass:** returns nothing, or each remaining hit has a concrete value in its place. Cut any sentence you cannot fill with a value.

## Gate 7.3: Personification

No component is given a verb it cannot perform (see `writing-rules.md`, Rule 1).

```bash
grep -rniE "(model|llm|graph|vector|store|array|list|index|walk|pagerank|embedding|cache|queue|table) (knows|decides|chooses|wants|remembers|keeps|thinks|understands|realizes|sees|picks|likes|prefers|learns|filters|stores|ranks|selects)" "$DOCS" \
  | grep -viE "the code|the function"
```

**Pass:** returns nothing, or each hit truly has that actor performing that verb. Reassign the verb to the code (or to the model's "generates") where it is wrong.

## Gate 7.4: Term consistency

Every alias in prose sits beside a bridge clause or inside a `<code>` block.

- For each ledger concept that has aliases, grep each alias across the document.
- For every hit, confirm it is inside `<code>`/`<pre>`, or the same sentence links it to the canonical term.

```bash
# example for one alias; repeat per alias from the ledger
grep -rniE "\bALIAS\b" "$DOCS"
```

**Pass:** no alias appears in bare prose without a bridge.

## Gate 7.5: Undefined term

Every ledger term's first occurrence in the document is its definition, not a use.

- For each canonical term, find its first occurrence (reading order across pages) and confirm that sentence defines it.

```bash
# find the first file/section a term appears in
grep -rni "\bTERM\b" "$DOCS" | head
```

**Pass:** no term is used before it is defined.

## Gate 7.6: Continuity

Spot-read the document: every sentence picks up from the previous one (see `writing-rules.md`, Rule 2).

- Pick each section's first three sentences and each pipeline/step list. For each sentence, name the word or idea in the previous sentence it starts from.
- A sentence whose first noun was never introduced fails; rewrite it so a prior sentence introduces that noun.

**Pass:** no sentence starts from an unknown noun; each step's subject is the previous step's output.

## Gate 7.7: Attribution

Each action is credited to the actor that performs it.

- Re-read every sentence containing a model/LLM, a data structure, and the code. Confirm the verb belongs to the named actor: the model *generates*, the code *selects/filters/sorts/writes*, the structure *holds/is read*.

**Pass:** no action is credited to a component that cannot perform it.

## Gate 7.8: Link integrity

Every clickable node, breadcrumb, and navigation link points to a page that exists and an anchor that exists in it. A dead drill-down link is the one defect that silently breaks the "zoom into detail" promise of a multi-page site.

- Extract every `href` from the document (diagram `<a href>`, nav cards, breadcrumbs, prev/next).
- For each, confirm the target file exists in the output folder; if it has a `#anchor`, confirm an element with that `id` exists in the target.

```bash
# list every href target, then eyeball (or script) that each file + anchor exists
grep -rhoE 'href="[^"]+"' "$DOCS" | sed -E 's/href="//; s/"$//' | sort -u
```

**Pass:** every internal link resolves to an existing page and, where present, an existing anchor; no `href` points at a missing file or `#id`.

## Gate 7.9: Educational explanation

Read and run the **Educational acceptance test** in `educational-contract.md` after Gates 7.1 to 7.8 pass.

This gate catches a failure that source verification cannot: a document can cite every implementation fact correctly while still teaching no newcomer why the system exists, why each layer exists, or what its contracts mean.

**Pass:** every section has a clear problem → mechanism → guarantee → trade-off/failure boundary; the running example advances through each appropriate section with concrete state. Diagrams teach transformations or decisions using real values; code, external evidence, illustrative examples, and inferences are visibly distinguished.

---

## Gate 7.10: Derivation

Nothing is used before it is derived. Every term is defined before its first use, and every value is built from what precedes it with its origin labelled.

- For each formula or computed value, confirm every input is introduced before the formula, and that the value carries its origin: input / configuration / constant / derived.
- A formula whose terms appear for the first time *inside* the formula fails; so does a value with no stated origin.

**Pass:** no term or value is used before it is derived, and every value names where it comes from.

## Gate 7.11: Representation

Every diagram teaches a transformation, relationship, decision, or state transition, never a list of parts.

- For each diagram, ask what it *encodes*: an arrow that moves data, a labelled decision, a state change, a containment/cardinality. A diagram that is a set of boxes with no labelled arrows between them fails.
- Confirm every arrow is labelled with what moves or what triggers it, and that the diagram is full size inside a horizontally scrollable box (explicit `width`/`height` equal to the `viewBox`; not shrunk to fit).

**Pass:** no diagram merely enumerates components; every arrow is labelled; every diagram scrolls at full size.

## Gate 7.12: Entry point

Every page defines or links every concept it uses. No page depends on a prior page.

- For each page, list the concepts it names; for each, confirm it is defined on the page or linked to the page that owns it.
- A page whose first paragraph uses a term only defined on an earlier page fails.

**Pass:** any page, opened alone, gives the reader every concept it uses, inline or by link.

## Gate 7.13: Configuration axis

Every behavioral claim states the axis it holds on. No branch is presented as the whole system.

- Identify the axes the system varies on (deployment target, mode, feature flags, configuration).
- For each behavioral claim, confirm it either holds on all branches or names the branch it holds on.
- A claim that describes one branch as the universal behavior fails.

**Pass:** every behavioral claim is qualified across the configuration axes it depends on, and simplifications are labelled as simplifications.

## Gate 7.14: Annotated blocks

Every block whose parts need explaining uses the annotated format; no block hides a conditional part.

- Find every code block, prompt, template, pseudocode block, and text-based flow.
- For each, ask: does any part need a comment (a variable, a conditional, an optional part, a caution)? If yes, it must use `.ann` (highlight + hover comment), not a plain `<pre>`.
- For every prompt or template, confirm each conditional part is highlighted and its comment states the exact condition.
- Confirm no `.ann` sits inside a `.card` (the card clips the hover box).
- List every place where a comment would help the reader but is missing, and add it.

**Pass:** no block with explainable parts is left plain; every conditional part is marked with its condition; every highlight has a hover comment.

## Gate 7.15: Prose register

The page reads as writing, not as generated text. Every other gate checks whether a sentence is true, derived, and linked. This one measures the prose itself. `references/prose-register.md` holds the rules it enforces.

```bash
# Resolve the INSTALLED copy of this skill, which is the folder this SKILL.md
# was loaded from. The <version> segment of that path is the `version` field of
# the flow entry in ~/.claude/plugins/installed_plugins.json.
SKILL_DIR="$(jq -r '.plugins["flow@claude-assets"][0].installPath' \
  ~/.claude/plugins/installed_plugins.json)/skills/explaining-code"

make -C "$SKILL_DIR" check-prose DOCS="$DOCS"

# skip a path, or change a budget
make -C "$SKILL_DIR" check-prose DOCS="$DOCS" EXCLUDE='<glob>' ARGS='--max-page 6000'

# the same resolution without jq
SKILL_DIR="$HOME/.claude/plugins/$(grep -o 'cache/claude-assets/flow/[0-9a-f]*' \
  ~/.claude/plugins/installed_plugins.json | head -1)/skills/explaining-code"
```

`DOCS` is the folder holding the pages you produced, in the project you documented. `SKILL_DIR` is the installed copy of this skill: the run has to satisfy the gate the session actually loaded.

Two paths beside it are never `SKILL_DIR`. A source checkout is not what the session loaded, and the marketplace clone under `plugins/marketplaces/` is a copy of the marketplace, not the installed plugin.

The `check-prose` target runs `scripts/check_prose.py` through `uv run`, which reads the PEP 723 block at the top of the script and provides the interpreter and its dependencies. There is no venv and no install step. Call the target, not the script, so the command is the same in every project.

An installed copy that predates this gate has no `Makefile` and no `scripts/` folder, and `make` then fails with `No rule to make target`. Reinstall the plugin before running the gate.

The script counts, and it fails on a threshold: em and en dashes, curly quotes, sentences over the budget, the mean sentence length, over-long table cells, over-long pages, vocabulary density, leaked chat, and unfilled placeholders. It prints `FAILURES: <n>`. That number must be 0.

Read the report as a density reading, not as a list of crimes. One hit on a page means reread that sentence. Three hits per 1000 words means rewrite the section.

Use the skill's `Makefile` target when a host hook refuses a direct interpreter call. Do not skip the gate.

Point it at the pages the skill produced. This skill's own instruction files, its `assets/`, and `references/prose-register.md` are outside the budgets, so exclude them: `--exclude '*prose-register.md'`, or raise `--max-page` for them.

**Pass:** `FAILURES: 0`, every warning read and either fixed or consciously kept, and the readings inside the budgets in `prose-register.md`.

---

## After all fifteen pass

Open the document in a browser once. Confirm the diagrams render and the links work. Then tell the user the file path and a one-line summary of what the document covers.

Do not ask the user to proofread for the problems these gates check. That is your job, done here.
