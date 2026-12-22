---
name: explaining-code
description: Produce accurate, consistent, easy-to-read HTML documentation that explains a codebase — one feature, one subsystem, or a whole repository — by reading the real source and tracing every claim to its source symbol. Use this whenever the user asks to "explain how X works", "document this repo/feature", "walk me through the codebase", "create a diagram of this flow", "how does this module/pipeline/endpoint work", or wants a visual, structured explanation of code they can keep and share. Prefer this skill over an off-the-cuff prose answer whenever the explanation would benefit from structure, diagrams, or a document the user keeps — even if they do not say the word "documentation".
disable-model-invocation: false
---

# Explaining Code

## Unsupported hosts

If the active host is neither Claude Code nor Codex, tell the user this skill has no validated integration there and suggest opening a support ticket at https://github.com/tushar2708/claude-assets/issues/new.

Build a documentation site (or a single page) that explains a codebase so a newcomer can follow it. The output is HTML with hand-drawn diagrams. Every sentence is traced to the real source; nothing is guessed.

This skill works in **eight phases, in order**. Each phase has one job and one exit condition. You do not start a phase's work until you have created its task; you do not leave a phase until its exit condition holds. Phase 7 runs a set of gates **one at a time**, and Phase 8 is a **mandatory second pass**: a per-page quality checklist that every page must answer YES to. A document that fails any gate, or any checklist item, is not finished.

## Create the task list first (mandatory, before any work)

**Create these tasks immediately, before you read any code, before you look at anything else.** Do it now, using these exact titles, in whatever task tracker the harness provides. Pick the tracker from the reference at `../../assets/tracking/README.md` (Claude Code native tasks → `local/claude-tasks.md`; another host → `local/todo-file.md`; plus any declared cloud tracker).

Creating them is **mandatory even though you do not yet understand their details.** You are not expected to know what each task involves at this point. You will learn that as you move through the skill, phase by phase. Create them anyway, with these exact words:

```
1  Analysis & scope
2  Fix the vocabulary — the domain-design step
3  Verify the code against the lexicon
4  Structure & skeleton
5  Fill content
6  Whole-document consistency pass
7  Run the mechanical gates 7.1 to 7.15
8  Mandatory second pass — quality checklist
```

Then work the list in order: do not start a phase until its task exists, and do not mark a task done until its exit condition holds. The phases below add their sub-tasks as you reach them.

## Why this discipline exists

A reader cannot see the code; they can only see your sentences. If a sentence names a thing you never defined, switches to a new word for an old concept, or states a fact you never verified, the reader is lost. Your document is worse than nothing, because it is confidently wrong. The phases below exist to make those three failures impossible, not unlikely. Follow them even when a shortcut is tempting; the shortcut is exactly how the errors get in.

## Anti-laziness contract (read before you start)

Your goal is a document that is **accurate** and **easy to understand**, not a document that was cheap to produce. That means:

- **Read the actual code for every claim.** Never describe behavior from a function's name, a comment, or your prior knowledge of similar systems. Open the code. If you have not read it in *this* repository, you do not know it.
- **Trace, do not skim.** When a function calls another, follow the call. "Candidate", "node", "weight", "handler". Each is a concrete type in this repo; find its definition before you use the word.
- **Derive, do not state.** Nothing is used before it is derived. Every term is defined before its first use; every value is built from what precedes it and labelled by origin (input / configuration / constant / derived). A formula or a behavior is the *end* of a derivation, never the start.
- **Define before use.** Every term gets a definition the first time it appears, and its source symbol.
- **One concept, one word.** Pick one word per concept and keep it. When you must introduce a second word (often because the code's variable name differs), link the two in the same sentence.
- **Do the whole-document read.** Before you show anything, read the finished document end to end as a stranger would, and run every gate. Do not outsource proofreading to the user.
- **Explain, do not inventory.** A newcomer must learn the real problem, the mechanism chosen to solve it, its guarantee, and its trade-off or failure boundary. Read `references/educational-contract.md` before writing; it defines the required Explanation Brief and page contract.

If you catch yourself writing a sentence you cannot back with a source symbol, stop and go read the code.

## The code-symbol policy (concept first, code second)

Explanation comes first; the code is evidence, not the subject.

- **Explain the concept, then cite the symbol.** Never open a topic with an identifier. State the problem and the mechanism in domain words, then give the source symbol as evidence. Both must be present: a claim with no symbol is unverified; a symbol with no explanation is an index entry.
- **Cite a symbol, never a line number.** The citation unit is `file:class/struct:function/method` (e.g. `limiter.go:RateLimiter.Allow`). Line numbers drift on every edit, so they are never used anywhere in this skill's output or its working artifacts.
- **Never cite a minified or obfuscated identifier** (e.g. `a$b`, `q58`). It is not a symbol (it has no readable class/function path), so it can never satisfy the citation rule.
- **Per-project override: source-free.** When the project says the document must be source-free (it must read as if it never saw the code), cite nothing: no file, no symbol, no line number. Everything else in this skill still applies.

## Task details (the sub-tasks each phase adds)

The eight tasks at the top are the spine. Each phase adds its own sub-tasks as you reach it; for reference, the full expansion:

```
2  Fix the vocabulary — the domain-design step
   2.1  List every concept the document will name
   2.2  Invoke flow:domain-design for the glossary + context map (describe, never redesign)
   2.3  Assign one canonical term and one owning context per concept
   2.4  Record aliases, kind, and the defining source symbol
3  Verify the code against the lexicon
   3.1  Read the entry point(s) top to bottom
   3.2  Trace each call into its callee
   3.3  Fill the Verification Log (claim → source symbol)
   3.4  Close the gaps the classification exposed (identity, lifecycle, containment, boundaries)
5  Fill content                     — one sub-task per section
6  Whole-document consistency pass  — one sub-task per section
7  Run the mechanical gates 7.1 to 7.15 — one sub-task per gate
8  Mandatory second pass — quality checklist — one sub-task per checklist item (every answer must be YES)
```

Create the per-section sub-tasks for Phases 5 and 6 (one per section) when you build the skeleton in Phase 4, so each section is tracked through writing and the consistency pass.

---

## Phase 1 — Scope & setup

**Goal:** know exactly what you are explaining and set up the three artifacts the later phases depend on.

1. Read `references/educational-contract.md`. Pin the scope with the user if unclear: a single feature/function, one subsystem, the whole repository, or a **branching process** (one entry that forks into parallel paths; e.g. a deploy flow that splits by target). One feature → a single page; whole-repo or branching process → a multi-page site. Both use the same shell.
2. Choose **one running example** drawn from the repo's own data (a real request, a real test input, a real record) or, for a process, **one concrete run** (one real deploy, one real job, with its real ids/hosts/values). You will thread this one example through every section so the reader follows concrete values, not abstractions.
3. Create three working artifacts you will fill as you go (keep them in your scratch space, not in the output):
   - a **Term Ledger** (the vocabulary source of truth); see `references/term-ledger.md`.
   - a **Verification Log**: a flat list of `claim → source symbol`.
   - an **Explanation Brief**: reader/workload context, example lineage, per-layer problem→mechanism→guarantee→boundary map, evidence classes, and diagram plan; see `references/educational-contract.md`.
4. Fix the **code-symbol policy** for this project: does the document cite source symbols (the default) or is it source-free? (see "The code-symbol policy"). Ask the user if the project's convention is not already clear.
5. Decide the output location. Default: a `docs/<topic>/` folder in the repo (multi-page) or one `<topic>.html` (single feature). Copy the shared shell from `assets/` (see Phase 4).

**Exit condition:** scope, running example, output location fixed; the Explanation Brief is complete enough to show why every planned section exists; all three artifacts created.

## Phase 2 — Fix the vocabulary (the domain-design step)

**Goal:** fix the domain's vocabulary and its ownership *before* writing, so you never switch words mid-document and never explain one concept in two places.

1. **Discover the nouns first.** From Phase 1's scope and your first read of the code, list every concept the document will name, breadth over depth. You cannot define a term you have not found.
2. **Invoke `flow:domain-design` in its Session mode**: the glossary and the context map only; skip its design steps (it must not produce a design). Constrain it exactly: these constraints are part of *this* skill and override any design ambition:
   - **Describe the domain as it stands. Suggest nothing.** It defines what the system *is*, never what it *should be*.
   - **No code changes, no improvement suggestions, no redesigns.** If it proposes a change, drop the proposal.
   - **On a name conflict, disambiguate by context, not by renaming.** When one word means different things in different contexts, keep the domain's real name and add a context-derived prefix or suffix beside it (e.g. `dream batch` vs the ingestion lane `batch`).
   - **Never a line number**: location is `file:class/struct:function/method` only (see "The code-symbol policy").
   - Its glossary is the vocabulary source of truth; its context map is the ownership map.
3. **Adopt the glossary as your Term Ledger**, extended with the columns this skill needs (Kind, source symbol, relationships); see `references/term-ledger.md`. One row per concept, one canonical term, one owning context.
4. **Freeze the lexicon.** From here, the canonical term is the only word in prose.

**Exit condition:** every concept has a canonical term, a definition, an owning context, and a source symbol; the context map records how concepts relate and which context owns each.

## Phase 3 — Verify the code against the lexicon

**Goal:** turn "I think it works like this" into "it works like this, here", for every term the frozen lexicon now fixes.

Read `references/writing-rules.md` first (it defines what counts as a verified claim). Then:

1. Read the entry point(s) top to bottom, the public function(s) that start the feature or the repo's main flows.
2. Follow every call into its callee. Resolve each data object to its real type; fill that ledger row's source symbol.
3. For **every** fact you intend to write, open the code and add a `claim → source symbol` row to the Verification Log. A claim with no log row does not get written.
4. **Close the gaps the classification exposed.** Fixing the vocabulary forces questions the first read does not: what is each entity's identity, what is its lifecycle (its states), what does it contain versus reference by ID, and what crosses a context boundary. Answer each by reading the code, and record it.
5. If the user asks a pointed mechanism question ("is this an LLM or a classifier?", "is this cached?"), answer only after reading the wiring, never from expectation.

**Exit condition:** every planned claim has a Verification Log row with a source symbol; every term's definition and source symbol are filled; every boundary contract and lifecycle is resolved.

## Phase 4 — Structure & skeleton

**Goal:** get the shape right before filling it, so you never discover mid-write that a term is used before it is defined.

1. **Derive the structure from the context map.** Map each context to a page or a section; a context owns its vocabulary, so its concepts are defined there and linked, never re-explained, from elsewhere. Cross-context links come from the context map's relationships. Order the sections so each uses only terms defined earlier or in its own context page. A good default order within a context: orientation/basics → the concrete objects the system keeps → each object's exact shape → the flow(s) step by step → the algorithms/maths → any claims the project makes about itself.
2. Copy the shared shell from `assets/` (`style.css`, the page template, the index template). Never invent a new look. Consistency across pages and across runs comes from reusing this shell. The templates show the mandatory **zoom links**. A "Builds on" line zooms **out**, up to the context this page assumes. A "Where to go next" block plus clickable diagram stages zoom **in**, down to the pages that explain this page's parts. Every page carries both.
3. Write the **skeleton only**: every section heading plus its reader question, the problem it solves, and the running example's state-in/state-out from the Explanation Brief. For the whole-repo site, also write the landing page with product/workload orientation, navigation cards to each section, and (if the flow is non-trivial) one end-to-end pipeline diagram placeholder.
4. Read the skeleton top to bottom and confirm the order reads right.

**Exit condition:** all section headings exist with intents; the shell is in place; order verified.

## Phase 5 — Fill content

**Goal:** write each section so it is concrete, verified, and flows.

Fill one section at a time (track each as a sub-task). Follow the page contract in `references/educational-contract.md`. Explain why the layer or stage exists. Show the running example entering and leaving it. Then go **abstract (accurate) → concrete objects → exact data → code**. State the guarantee and trade-off/failure boundary. Name the handoff to the next stage.

Every sentence must satisfy all four rules:

- **Content contract:** name the *actor* that acts, the *data structure* it acts on, the *concrete value or operation*, and the *source symbol*. Give a verb only to an actor that can perform it.
- **Continuity (given → new):** begin each sentence from something already introduced and add exactly one new fact; the output of one step is the subject of the next; never introduce a noun that the previous sentence did not set up.
- **Every page is an entry point:** any concept a page uses is defined on that page or linked to the page that owns it. No page assumes a prior page was read.
- **Qualify across configuration axes:** before any behavioral claim, name the axes the system varies on (deployment, mode, feature flags, configuration) and state where the claim holds. Never present one branch as the whole system; label a simplification as a simplification.
- **Prose register:** read `references/prose-register.md` before the first sentence and write to its budgets. No sentence over 40 words with a mean of 22 or less. One new fact per sentence. No em dash and no en dash. Sentence case in headings. No section summary that repeats its section. No reasoning packed into a table cell, because a table is a lookup and the reasoning belongs in a paragraph below it.

Keep the two genres apart. This skill writes explanation, and explanation has a narrative order: problem, mechanism, exact objects, code. A long lookup list belongs in a reference page that the explanation links to, never mixed into the explanation itself.

Use the shared diagram grammar in `references/diagram-grammar.md` and the diagram contract in `references/educational-contract.md`. Diagrams use hand-authored inline SVG, not a diagram library. They are laid out **horizontally at full size inside a horizontally scrollable box**: give the `<svg>` `width`/`height` equal to its `viewBox`, and wrap it in `.diagram`. Colors and shapes are fixed per node kind. Every stage box is clickable to its section or detail page. **Real values shown, never placeholders alone.** A diagram must teach a transformation, decision, state transition, or collaboration. It must not merely list components. Pick the diagram type by what you are explaining: a **pipeline/flow** (with branch, parallel, and external-service nodes for control flow), a **sequence/collaboration** diagram for numbered runtime interactions across actors, or a **state-transition table** for retries, idempotency, and resume. Thread the running example through text and diagrams.

When a section shows a code block, prompt, template, or pseudocode whose parts need explaining, use the annotated block in `references/annotated-code.md`: highlight each part, give it a numbered marker, and add a matching note. A **conditional** part must state the exact condition it depends on. For a plain block with no commentary, use a normal `<pre>`.

**Exit condition:** every section filled; every factual sentence maps to a Verification Log line; the running example appears throughout.

## Phase 6 — Whole-document consistency pass

**Goal:** catch the errors that only appear when the document is read as a whole, the ones that a section-by-section write cannot see. **This is the phase most often skipped, and skipping it is how term-jumping and broken flow survive.**

Read the **entire finished document** top to bottom, as a reader with no prior context. Then, for each term and each section (track each section as a sub-task):

1. Confirm every term is **defined before it is used**: its first appearance in the document is its definition, not a use.
2. Confirm only the **canonical** term appears in prose; every alias either sits in a code block or carries a bridge clause linking it to the canonical term.
3. Confirm the **continuity** holds across sentence and section boundaries: the first noun of each sentence is already known to the reader; the subject of each step is the output of the previous one.
4. Confirm every section still satisfies the Explanation Brief: problem → mechanism → guarantee → trade-off/failure boundary, with the example advancing to the next state.
5. Confirm every page reads as an **entry point**: any concept it uses is defined on the page or linked to its owner; no page depends on a prior page.
6. Confirm **one owner per concept**: no concept is explained in two places; the second place links to the first.
7. Confirm every behavioral claim is **qualified across the configuration axes** it depends on.
8. Confirm the prose meets the register budgets in `references/prose-register.md`. Run the gate here, from the installed copy of this skill, and not only in Phase 7, so a register failure is fixed while the section is still fresh: `SKILL_DIR="$(jq -r '.plugins["flow@claude-assets"][0].installPath' ~/.claude/plugins/installed_plugins.json)/skills/explaining-code"` then `make -C "$SKILL_DIR" check-prose DOCS=<output folder>`.
9. Fix every break here, as a set, not one line when the user points at it.

**Exit condition:** one coherent lexicon end to end; no term used before definition; no silent word-switch; flow unbroken; the register check reports no failure.

## Phase 7 — Run the gates, one at a time

**Goal:** a mechanical final check. Read `references/gates.md` for the exact commands. Run each gate as its own sub-task; a gate that fails sends you back to fix, then you re-run it. Do not present until all pass.

1. **Verification gate**: every factual sentence maps to a Verification Log row, and every citation is a source symbol (`file:class/struct:function/method`), never a line number (or, in source-free mode, no citation at all).
2. **Vagueness gate**: the vague-word grep returns nothing.
3. **Personification gate**: no component is given a verb it cannot perform.
4. **Term-consistency gate**: every alias in prose sits beside a bridge clause or inside `<code>`.
5. **Undefined-term gate**: every ledger term's first occurrence is its definition.
6. **Continuity gate**: every sentence picks up from the previous one (spot-read).
7. **Attribution gate**: each action is credited to the actor that performs it (the code vs an LLM vs the graph library vs the store).
8. **Link-integrity gate**: every clickable node, breadcrumb, and nav link resolves to a page that exists and an anchor that exists in it.
9. **Educational-explanation gate**: run the reader acceptance test in `references/educational-contract.md`; a factual code index that cannot explain purpose, lineage, guarantees, and boundaries fails.
10. **Derivation gate**: nothing is used before it is derived: every term is defined before first use, and every value is built from what precedes it with its origin labelled.
11. **Representation gate**: every diagram encodes a transformation, relationship, decision, or state transition (never a list of parts), every arrow is labelled, and every diagram is full size inside a horizontally scrollable box.
12. **Entry-point gate**: every page defines or links every concept it uses; no page depends on a prior page.
13. **Configuration-axis gate**: every behavioral claim states the configuration axis it holds on; no branch is presented as the whole system.
14. **Annotated-blocks gate**: every code/prompt/pseudocode block whose parts need explaining uses the annotated format (`.ann`, highlight + hover comment); every conditional part is marked with its condition; find and fill every place where a comment is missing.
15. **Prose-register gate**: `make -C <this skill's folder> check-prose DOCS=<output folder>` prints `FAILURES: 0`, and every reading sits inside the budgets in `references/prose-register.md`: dashes, curly quotes, sentence length, table cells, page length, and vocabulary density. The script counts what the eye stops noticing in a long document.

**Exit condition:** all fifteen gates pass. Then run Phase 8. Do not present the document until Phase 8 also passes.

## Phase 8 — The mandatory second pass (quality checklist)

**Goal:** catch the low-effort failures that survive every earlier phase, the ones a model writes past even with the rule in front of it. This is a **second, independent pass over the finished document, page by page, read as a stranger.** It is mandatory and not skippable. The mechanical gates (Phase 7) are greps; this pass is the holistic read they cannot do.

For **every page**, answer every question below. **Every answer must be YES.** A single NO sends the page back for repair, and the whole pass re-runs on that page. Track each question as a sub-task.

1. **End-to-end, no assumptions.** Does this page explain its topic end to end, so a reader needs no other page to follow it, and does every concept it uses get defined on the page or linked to the page that owns it? (No assumed prior reading.)
2. **Zoom out, then in.** Does the page open with the problem and the context in plain language, and only then zoom into the mechanism, the exact objects, and the code?
3. **Not too zoomed in.** Does the page avoid opening at code-level detail, and does no identifier, file, or symbol appear before the concept it names is explained?
4. **Not too zoomed out.** Does the page go all the way down to the concrete code-level detail (the real fields, values, symbols, and steps), instead of stopping at a high-level description?
5. **Concept before code.** Wherever a source symbol appears, is the concept explained first and the symbol given as evidence second?
6. **Derived, not stated.** Is every term defined before its first use, and is every value built from what precedes it with its origin labelled (input / configuration / constant / derived)?
7. **Symbols, never line numbers.** Is every citation a source symbol (`file:class/struct:function/method`), never a line number, never a minified/obfuscated identifier? (In source-free mode: no citation at all.)
8. **One owner per concept.** Does each concept have exactly one canonical term and one owning context, and is no concept explained in two places (the second place links to the first)?
9. **Horizontal, whole-flow diagrams.** Is every diagram a left-to-right, horizontally scrollable, full-size diagram that shows the entire flow (every branch drawn and rejoined), never top-to-bottom, never shrunken to fit, never a partial flow?
10. **Diagrams show relationships.** Does every diagram encode a transformation, relationship, decision, or state transition (with a labelled arrow between the boxes that relate), rather than a list of parts?
11. **Configuration axes.** Is every behavioral claim qualified across the configuration axes it depends on (deployment, mode, feature flags, configuration), with no single branch presented as the whole system?
12. **Verified, not guessed.** Is every factual sentence backed by a Verification Log row, read from the code and never from a name, a comment, or memory?
13. **Running example.** Does the running example appear in every appropriate section and advance its state each time, rather than repeat as decoration?
14. **No filler.** Does the vague-word grep return nothing, and is every statement concrete (a real value or operation, not a hand-wave)?
15. **Prose register.** Does the page stay inside the budgets in `references/prose-register.md`? Those budgets require sentence case in headings and ban a sentence over 40 words, an em dash or en dash, a curly quote, a section summary that repeats its section, and reasoning packed into a table cell. Does it avoid the sentence shapes that file bans, which a word list cannot catch, such as puffed significance, a participle tail, and negative parallelism?

**Exit condition:** every page answers YES to all fifteen questions. Only now do you show the user the file path and a one-line summary.

---

## Output shape

- **Whole repository** → a small static site: `index.html` (orientation + nav + one end-to-end diagram) and one page per subsystem, all linking the shared `style.css`.
- **One feature** → a single page with the same shell: title bar, abstract, the objects it touches, one pipeline diagram, the exact steps with the running example, one comparison, and a source table.
- **Branching process** → a hierarchical site: `index.html` shows one entry that forks into the parallel paths (a branch node). Each path links to a path-overview page. Each big box on a path links to its own subsystem page, and a subsystem page may link to **one** further level. Cap the tree at **three levels**. Deeper nesting loses the reader (NN/g). Pages below the landing carry a breadcrumb trail (`Home › Path › Subsystem`) in the top bar, not just prev/next.

Keep the structure, sentence style, diagram grammar, and look-and-feel identical across every document you produce, so a reader who has seen one of your pages can read any other without relearning.

## Reference files

- `references/writing-rules.md`: the content contract, the continuity (given→new) rule, the term-switch bridge rule, and what counts as a verified claim (source symbols, never line numbers), with examples. Read in Phase 3; apply in Phase 5 to 7.
- `references/term-ledger.md`: the Term Ledger template and how to build it (from the domain-design glossary). Read in Phase 2.
- `references/gates.md`: the fourteen gates with exact grep commands and pass/fail criteria. Read in Phase 7.
- `references/diagram-grammar.md`: the inline-SVG diagram grammar (colors, shapes, control-flow and sequence and state types, clickable stages, real values). Read in Phase 4 to 5.
- `references/educational-contract.md`: the mandatory prewriting Explanation Brief, first-principles page contract, evidence labels, diagram meaning contract, and final reader acceptance test. Read in Phase 1; apply in Phases 4 to 7.
- `references/annotated-code.md`: the annotated code/prompt/pseudocode block (highlight kinds, numbered markers, notes, conditional parts), with its `.ann` styles in `assets/style.css`. Read in Phase 5.
- `references/prose-register.md`: the prose rules every other gate is silent on: the specificity test, the vocabulary list, the banned sentence shapes, the length budgets, the punctuation and heading rules, and the line between explanation and reference. Read in Phase 5 before writing; apply in Phases 5 to 8.

## Scripts

- `Makefile`: the entry point for the gate, and the only way to run it. Resolve the installed copy of this skill first, which is the folder this SKILL.md was loaded from, then run the target:
  `SKILL_DIR="$(jq -r '.plugins["flow@claude-assets"][0].installPath' ~/.claude/plugins/installed_plugins.json)/skills/explaining-code"`
  `make -C "$SKILL_DIR" check-prose DOCS=<output folder>`
  `make help` lists the targets. `EXCLUDE='<glob>'` skips a path, and `ARGS='<flags>'` changes a budget. The `installPath` ends in the plugin's `version`, an abbreviated git SHA, so never guess that segment and never glob for it, because several versions stay cached. An installed copy that predates the gate has no `Makefile`, and `make` then reports `No rule to make target`: reinstall the plugin first.
- `scripts/check_prose.py`: the counting gate (7.15). The target runs it through `uv run`, and its interpreter requirement and its dependencies travel inside it as a PEP 723 block. It measures the finished pages and prints `FAILURES: <n>`. Run gate 7.15 in Phase 6 and again in Phase 7.

## Assets (the shared shell — copy, do not reinvent)

- `assets/style.css`: the one stylesheet every page links.
- `assets/page-template.html`: a single feature page / one section page.
- `assets/index-template.html`: the landing page with navigation for a multi-page site.
