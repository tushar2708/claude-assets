# Annotated code, prompts, and pseudocode

Use this for any code block, prompt, template, or pseudocode whose parts need
explaining. It highlights a part, and **hovering it shows a comment box next to it**
(Google-Docs style). Styles live in `assets/style.css` (the `.ann` block).

## When to use it

- A prompt with **conditional** parts ("added only when …").
- Code where some lines matter and others are boilerplate.
- Pseudocode whose variables come from different places.
- A template with optional slots.

For a plain code block with no commentary, use a normal `<pre>`. Reach for `.ann`
only when at least one part needs a comment.

## Markup

```html
<figure class="ann">
  <pre><code>Extract every fact. <span class="hl hl-cond">Set buckets only if listed below.<span class="cmt">Added only when the namespace has buckets. <b>Conditional.</b></span></span>
Write each as <span class="hl hl-var">one sentence<span class="cmt">Always required; never split a fact across sentences.</span></span>.</code></pre>
</figure>
```

The `<span class="cmt">` is the comment. It appears on hover, above the highlighted
text, and is hidden otherwise. It is nested inside the highlight, so it is anchored
to exactly the part it explains.

## The four highlight kinds

| Class | Meaning | Use for |
|---|---|---|
| `hl-var` | a variable slot | a value filled at run time |
| `hl-cond` | conditional | a part added only under a stated condition |
| `hl-opt` | optional | a part that may be absent |
| `hl-note` | caution | a part that surprises or can fail |

Add a legend only when a block uses two or more kinds:

```html
<div class="ann-legend">
  <span class="swatch" style="background:rgba(163,90,0,.42)"></span>conditional
  <span class="swatch" style="background:rgba(47,111,222,.35)"></span>variable
</div>
```

## Rules

- Every highlight carries a comment in a nested `<span class="cmt">`.
- A `hl-cond` comment must state the **exact condition** it depends on.
- One idea per comment. Keep each to one sentence or two.
- Put the real text in the block; never a placeholder when the value is known.
- Highlight only what the comment explains; leave the rest unmarked.
- Do not nest highlights.
- Do not put `.ann` inside a `.card` — the card clips the hover box. Use `.ann` on its own.
- Use `.ann` for prompts too; a prompt is just text with slots.
- Hover boxes open to the **top-right** of the highlight, as a yellow note; keep the block clear of fixed headers above it.

## Worked example — a prompt with a conditional part

```html
<figure class="ann">
  <pre>Document:
title: <span class="hl hl-var">{title}<span class="cmt">Filled from the document; "Untitled" when absent.</span></span>
<span class="hl hl-cond">extraction rule: {filterPrompt}<span class="cmt">Added only when the org enabled the LLM filter and set a filter prompt. <b>Conditional.</b></span></span></pre>
</figure>
```

Hovering `{title}` shows the first comment; hovering the `extraction rule:` line shows
the second.

## Why it matters

A prompt read as flat text hides that half of it is conditional. Marking the
conditional parts, and stating each condition, is what makes the prompt honest.
