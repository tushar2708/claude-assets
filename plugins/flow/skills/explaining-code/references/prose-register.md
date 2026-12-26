# Prose register

Read this in Phase 5, before writing a sentence. Apply it in Phases 5 to 8. Gate 7.15 checks it with `scripts/check_prose.py`.

## The one rule

Aim for specificity, not for a tone. The defect this file removes is an abstract sentence where a number, a name, or an operation belongs. Formal prose is not a defect.

Both of these sentences pass every other check in this skill, because both are true:

- "The shard count is configurable." (true, and empty)
- "`WithShards(n)` sets the number of streams; the default is one." (true, and checkable)

Write the second one.

## What is not a sign of machine writing

Do not correct these. Correcting them makes the document worse.

- Correct grammar, a formal register, and a consistent style.
- One transition word on its own. A pile of them is the sign, not one.
- One em dash on its own. See "Punctuation" for the rule this skill still applies.
- A short sentence for emphasis, or a deliberate repeated opening.
- Dry, plain prose with no personality.
- Real alternatives a reader would weigh, in a design or comparison section.
- Scope statements, limits, warnings, and corrections.
- Curly quotes in text quoted from elsewhere. Leave quoted text alone.

## Vocabulary

Do not write these in prose. Write the thing the word was standing in for.

| Do not write | Write |
|---|---|
| Additionally, Moreover, Furthermore | Also, or nothing |
| crucial, pivotal, vital, key, significant | What breaks without it |
| leverage, utilize | use |
| robust, powerful, seamless, comprehensive, holistic | What it does, with the limit |
| delve, dive into, unpack | explain |
| landscape, ecosystem (figurative) | The named things |
| tapestry, testament, underscores, showcases, highlights (verb) | The plain claim |
| in order to | to |
| it is important to note that | Nothing. State the fact. |
| aligns with, fosters, ensures, enables | What the code does, to what |
| endearing, enduring, valuable, invaluable | The number or the property |

The list goes stale. Every model generation changes which words it reaches for. Re-check the list when a new model writes most of the text. The specificity test under "The one rule" does not go stale.

An identifier is not prose. Code inside `<code>`, `<pre>`, or a fenced block is exempt.

## Sentence shapes

Each shape below has a repair, not a synonym. Rewrite the sentence around its main point.

Puffed significance. Do not claim importance. State the effect.
Bad: "This marks a pivotal moment in the pipeline's evolution."
Good: "This step replaced the previous two-pass scan, which read every row twice."

Copula avoidance. Use `is` and `has`.
Bad: "The ledger serves as the vocabulary source of truth."
Good: "The ledger is the vocabulary source of truth."

A participle tail. End the sentence at the fact.
Bad: "The store writes the row first, ensuring a reader never sees a half-written record."
Good: "The store writes the row first. A reader therefore never sees a half-written record."

Negative parallelism. State the positive claim.
Bad: "This is not only a cache but a durable log."
Good: "This is a durable log. The cache is a read-through view of it."

A forced group of three. Use the real number of items.
Bad: "The design is fast, safe, and simple."
Good: "The design reads one row per unit. Two properties follow: it is fast, and a retry cannot duplicate a row."

A section summary that repeats its section. Cut it. The last step or argument already ended the section.

A challenges-and-outlook close. Say the limitation where it occurs. Do not add a closing reassurance.

A clipped tail negation. Write the clause.
Bad: "The value comes from the selected item, no guessing."
Good: "The value comes from the selected item, so the reader never has to guess it."

Leaked chat. Remove every sentence addressed to the operator rather than the reader: "I hope this helps", "let me know", "as we discussed".

An unfilled placeholder. Finish it or cut it: `[TBD]`, `[TODO]`, `{{value}}`, `XXX`.

Announcing the next point. State the point. Remove "let's look at", "here is what you need to know", "before we move on".

A deeper-truth opener. Remove "at its core", "the real question is", "what really matters". State the question.

A fake alternative. Remove an option no reader would weigh, and the clause that rejects it. Keep a real alternative.

An objection nobody raised. Keep it only when the text names who made it. Otherwise state the claim directly.

A heading repeated in its first sentence. Delete that sentence.

## Length budget

These are this skill's defaults. A project may override them in one place.

| Unit | Budget |
|---|---|
| Sentence | 40 words, with a mean of 22 or less. The gate fails one above 60 |
| Paragraph | 6 sentences |
| List item | 30 words |
| Section | 400 words, excluding tables, code, and diagram labels |
| Page | 1500 words, excluding tables, code, and diagrams |
| Table cell | 40 words |

One new fact per sentence. A sentence that carries two facts is two sentences.

## Punctuation and formatting

- No em dash and no en dash. Use a period, a comma, a colon, or parentheses.
- Straight quotes and straight apostrophes.
- Sentence case in headings. Capitalise the first word and proper nouns only.
- Bold marks a warning, or the label of one option in a reference list. It never decorates the opening term of a sentence.
- No emoji.
- No horizontal rule used as decoration.
- No heading whose first sentence repeats the heading.

## Genre: explanation against reference

This skill writes explanation. Explanation has a narrative order: the problem, then the mechanism, then the exact objects, then the code.

A table is a lookup. Put the decision or the value in the cell. Put the reasoning in a paragraph below the table. A cell that needs 200 words is a section hiding inside a table.

Do not mix the two genres on one page. When a page needs a long lookup list, write the explanation and link to the reference.

## Checking it

Run the gate with `make -C "$SKILL_DIR" check-prose DOCS=<output folder>`, where `SKILL_DIR` is the installed copy of this skill, resolved as `"$(jq -r '.plugins["flow@claude-assets"][0].installPath' ~/.claude/plugins/installed_plugins.json)/skills/explaining-code"`. It counts, and it fails on a threshold rather than on a feeling. Gate 7.15 runs it.

Read the report as a density reading, not as a list of crimes. One hit in a page means reread that sentence. Three hits per 1000 words means rewrite the section.

The script cannot see these, so Phase 6 and Phase 8 keep them:

- an invented fact, or a claim that reads well and is untrue;
- puffed significance in a phrasing the word list does not carry;
- a summary that restates a section in different words;
- a fake alternative, or an objection nobody raised;
- a heading that the page then does not answer.

## Sources

- Wikipedia, [Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing), WikiProject AI Cleanup.
- Prisma docs, [ai-writing-signs.md](https://github.com/prisma/docs/blob/main/.claude/skills/docs-reader-review/references/ai-writing-signs.md).
- GitBook, [How to detect and fix low-quality AI-generated documentation](https://www.gitbook.com/blog/fix-ai-generated-documentation).
