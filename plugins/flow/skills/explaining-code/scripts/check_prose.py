#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""check_prose.py - the prose-register gate (gate 7.15) for the explaining-code skill.

The skill runs this through its Makefile, from the installed copy of the skill:
    SKILL_DIR="$(jq -r '.plugins["flow@claude-assets"][0].installPath' \
      ~/.claude/plugins/installed_plugins.json)/skills/explaining-code"
    make -C "$SKILL_DIR" check-prose DOCS=<path>

That target calls `uv run scripts/check_prose.py <path>`. uv reads the block
above and provides the interpreter, so calling the script directly needs no
setup either, but the Makefile is the documented path.

Usage:
    python3 check_prose.py DOCS [DOCS ...] [options]

DOCS is one file or one folder. HTML pages are measured on their visible text,
with <script>, <style>, <svg>, <pre> and <code> content removed. Markdown is
measured with fenced blocks and inline code removed.

Options:
    --max-sentence N   fail above N words in one sentence (default 60)
    --max-mean N       fail above a mean of N words per sentence (default 22)
    --max-cell N       fail above N words in one table cell (default 80)
    --max-page N       fail above N words on one page (default 1500)
    --max-vocab N      fail above N vocabulary hits per 1000 words (default 2.0)
    --exclude GLOB     skip a path matching GLOB; repeatable
    --json             print the report as JSON
    -q, --quiet        print only the summary line

Scope: point this at the pages the skill produced, which are the files the
budgets were written for. A heading keeps its punctuation, and quoted text is
not usage, so neither counts. The page budget does not apply to a skill's own
instruction file, its assets, or the policy file that names the banned words,
so leave those out of the run or raise the budget for them.

Exit code 0 when every check passes, 1 when any check fails.

The thresholds are the defaults in references/prose-register.md. The gate is a
density reading: the numbers tell the writer where to reread, not what to delete.
"""

from __future__ import annotations

import argparse
import fnmatch
import html as html_mod
import json
import os
import re
import statistics
import sys

# Words that carry no information in a technical explanation. Drawn from
# references/prose-register.md; re-check the list when a model generation changes.
VOCABULARY = [
    "additionally", "moreover", "furthermore", "crucial", "pivotal", "vital",
    "significant", "leverage", "utilize", "utilise", "robust", "seamless",
    "powerful", "comprehensive", "holistic", "delve", "landscape", "ecosystem",
    "tapestry", "testament", "showcase", "showcases", "showcasing", "underscore",
    "underscores", "underscoring", "fostering", "fosters", "aligns with",
    "enduring", "invaluable", "in order to",
]

# Phrases addressed to the operator rather than to the reader.
CHAT = [
    "i hope this helps", "let me know", "would you like", "as we discussed",
    "of course!", "certainly!", "great question", "you're absolutely right",
    "here is a", "here's a", "feel free to ask",
]

PLACEHOLDER = re.compile(r"(\[TBD\]|\[TODO\]|\{\{[^}]*\}\}|\bXXX\b|FIXME|\bTKTK\b)", re.I)

# A comma followed by a verb-ing clause: the participle tail.
PARTICIPLE_TAIL = re.compile(r",\s+(?:thereby\s+)?\w+ing\b")

# "serves as", "stands as", "acts as" where "is" belongs.
COPULA_AVOIDANCE = re.compile(r"\b(?:serves?|serving|stands?|standing|acts?|acting) as\b", re.I)

# "not only X but Y", "not just X, but Y".
NEGATIVE_PARALLELISM = re.compile(r"\bnot (?:only|just|merely)\b[^.!?]{0,80}?\bbut\b", re.I)

# A sentence may start with a capital, a digit, a quote, a bracket, a tag, or a
# lowercase proper noun such as this library's own name. Splitting on a wider set
# over-reports a long sentence rather than hiding one.
SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Za-z0-9\"'(\[<])")


class Findings:
    """One measured page, with the offending text kept for the report."""

    def __init__(self, path: str) -> None:
        self.path = path
        self.words = 0
        self.sentences: list[int] = []
        self.cells: list[int] = []
        self.long_sentences: list[tuple[int, str]] = []
        self.vocabulary: dict[str, int] = {}
        self.chat: list[str] = []
        self.placeholders: list[str] = []
        self.dashes = 0
        self.curly = 0
        self.bold_labels = 0
        self.title_case: list[str] = []
        self.tails: list[str] = []
        self.copula: list[str] = []
        self.negation: list[str] = []


def strip_html(raw: str) -> str:
    """Visible text of an HTML page: no scripts, no styles, no SVG, no code."""
    text = re.sub(r"(?is)<(script|style|head|svg)\b.*?</\1\s*>", " ", raw)
    text = re.sub(r"(?s)<!--.*?-->", " ", text)
    text = re.sub(r"(?is)<title\b.*?</title\s*>", " ", text)
    text = re.sub(r"(?is)<pre\b.*?</pre\s*>", " ", text)
    text = re.sub(r"(?is)<code\b.*?</code\s*>", " ", text)
    text = re.sub(r"(?is)<li\b[^>]*>\s*(?:<b>|<strong>)", "\n@BOLD-LABEL@ ", text)
    text = re.sub(r"(?i)<h[1-6]\b[^>]*>", "\n@HEADING@ ", text)
    text = re.sub(r"(?i)<t[dh]\b[^>]*>", "\n@CELL@ ", text)
    text = re.sub(r"(?i)</(p|div|li|tr|h[1-6]|table|section|figcaption|dd|dt)>", "\n", text)
    text = re.sub(r"(?i)<br\s*/?>", "\n", text)
    text = re.sub(r"(?s)<[^>]+>", " ", text)
    return html_mod.unescape(text)


def strip_markdown(raw: str) -> str:
    """Visible text of a Markdown file: no frontmatter, no fenced blocks, no inline code."""
    raw = re.sub(r"\A---\n.*?\n---\n", " ", raw, flags=re.S)
    text = re.sub(r"(?s)```.*?```", " ", raw)
    text = re.sub(r"(?s)^ {4,}\S.*$", " ", text, flags=re.M)
    text = re.sub(r"`[^`]*`", " ", text)
    text = re.sub(r"^\s*[-*]\s+\*\*[^*]+\*\*", "\n@BOLD-LABEL@ ", text, flags=re.M)
    return text


def measure(path: str, text: str, raw: str, max_sentence: int) -> Findings:
    found = Findings(path)
    found.bold_labels = text.count("@BOLD-LABEL@")

    # A heading keeps its punctuation, because the separator is not prose. A table
    # is a lookup, and the budgets count prose, so the word and sentence readings
    # come from the body alone. The rest of the checks still read the tables.
    body: list[str] = []
    prose_lines: list[str] = []
    headings: list[str] = []
    for line in text.splitlines():
        clean = line.replace("@BOLD-LABEL@", " ").replace("@HEADING@", " ").replace("@CELL@", " ").strip()
        if not clean:
            continue
        if "@HEADING@" in line or line.lstrip().startswith("#"):
            headings.append(clean)
            continue
        prose_lines.append(clean)
        if "@CELL@" not in line and not line.lstrip().startswith("|"):
            body.append(clean)

    prose = "\n".join(prose_lines)
    # A quoted phrase is documentation, not usage. Blank out quoted spans first.
    unquoted = re.sub(r'"[^"]*"', " ", prose)
    unquoted = re.sub(r"'[^']{3,}'", " ", unquoted)

    found.dashes = prose.count("—") + prose.count("–")
    found.curly = prose.count("“") + prose.count("’")
    for heading in headings:
        if is_title_case(heading):
            found.title_case.append(heading)

    lower = unquoted.lower()
    for word in VOCABULARY:
        hits = len(re.findall(r"\b" + re.escape(word) + r"\b", lower))
        if hits:
            found.vocabulary[word] = hits
    for phrase in CHAT:
        if phrase in lower:
            found.chat.append(phrase)
    found.placeholders = PLACEHOLDER.findall(prose)
    found.tails = [m.group(0).strip() for m in PARTICIPLE_TAIL.finditer(unquoted)][:10]
    found.copula = [m.group(0) for m in COPULA_AVOIDANCE.finditer(unquoted)][:10]
    found.negation = [m.group(0) for m in NEGATIVE_PARALLELISM.finditer(unquoted)][:10]

    found.words = sum(len(line.split()) for line in body)
    for line in body:
        for sentence in SENTENCE_SPLIT.split(line):
            words = len(sentence.split())
            if words:
                found.sentences.append(words)
            if words > max_sentence:
                found.long_sentences.append((words, sentence[:160]))
    return found


def is_title_case(heading: str) -> bool:
    """True when most capitalisable words start with a capital letter."""
    heading = re.sub(r"`[^`]*`", " ", heading)
    words = [w for w in re.findall(r"[A-Za-z][A-Za-z'-]*", heading)]
    if len(words) < 4:
        return False
    caps = sum(1 for w in words[1:] if w[0].isupper())
    return caps / max(len(words) - 1, 1) > 0.6


def measure_cells(path: str, raw: str) -> list[int]:
    """Word counts of every table cell, for HTML and Markdown alike."""
    cells: list[int] = []
    if path.endswith((".html", ".htm")):
        for match in re.finditer(r"(?is)<t[dh]\b[^>]*>(.*?)</t[dh]>", raw):
            text = re.sub(r"(?s)<[^>]+>", " ", match.group(1))
            cells.append(len(html_mod.unescape(text).split()))
    else:
        for line in raw.splitlines():
            if line.strip().startswith("|") and not re.match(r"^\s*\|[\s:|-]+\|\s*$", line):
                for cell in line.strip().strip("|").split("|"):
                    words = len(re.sub(r"`[^`]*`", " ", cell).split())
                    if words:
                        cells.append(words)
    return cells


def collect(targets: list[str], exclude: list[str]) -> list[str]:
    files: list[str] = []
    for target in targets:
        if os.path.isdir(target):
            for root, _, names in os.walk(target):
                for name in sorted(names):
                    if name.endswith((".html", ".htm", ".md")):
                        files.append(os.path.join(root, name))
        elif os.path.isfile(target):
            files.append(target)
    kept = [f for f in sorted(set(files)) if not any(fnmatch.fnmatch(f, pat) for pat in exclude)]
    return kept


def report(files: list[str], args: argparse.Namespace) -> tuple[dict, int]:
    pages: list[dict] = []
    total_words = 0
    total_vocab = 0
    sentences: list[int] = []
    failures: list[str] = []
    warnings: list[str] = []

    for path in files:
        raw = open(path, encoding="utf-8", errors="replace").read()
        text = strip_html(raw) if path.endswith((".html", ".htm")) else strip_markdown(raw)
        found = measure(path, text, raw, args.max_sentence)
        found.cells = measure_cells(path, raw)
        total_words += found.words
        total_vocab += sum(found.vocabulary.values())
        sentences.extend(found.sentences)

        if found.dashes:
            failures.append(f"{path}: {found.dashes} em or en dash")
        if found.curly:
            failures.append(f"{path}: {found.curly} curly quote or apostrophe")
        if found.chat:
            failures.append(f"{path}: chat left in the text: {', '.join(found.chat)}")
        if found.placeholders:
            failures.append(f"{path}: unfilled placeholder: {', '.join(sorted(set(found.placeholders)))}")
        if found.long_sentences:
            worst = max(found.long_sentences, key=lambda item: item[0])
            failures.append(
                f"{path}: {len(found.long_sentences)} sentence(s) over {args.max_sentence} words, "
                f"longest {worst[0]} words"
            )
        if found.words > args.max_page:
            failures.append(f"{path}: {found.words} words over the {args.max_page}-word page budget")
        over_cells = [c for c in found.cells if c > args.max_cell]
        if over_cells:
            failures.append(
                f"{path}: {len(over_cells)} table cell(s) over {args.max_cell} words, "
                f"largest {max(over_cells)} words"
            )
        if found.title_case:
            warnings.append(f"{path}: title-case heading(s): {'; '.join(found.title_case[:3])}")
        if found.bold_labels:
            warnings.append(f"{path}: {found.bold_labels} bold-label list item(s)")
        if found.tails:
            warnings.append(f"{path}: {len(found.tails)} participle tail(s), e.g. {found.tails[0]!r}")
        if found.copula:
            warnings.append(f"{path}: copula avoidance: {', '.join(sorted(set(found.copula)))}")
        if found.negation:
            warnings.append(f"{path}: negative parallelism: {found.negation[0]!r}")

        pages.append({
            "path": path,
            "words": found.words,
            "sentences": len(found.sentences),
            "longest_sentence": max(found.sentences, default=0),
            "vocabulary": found.vocabulary,
            "largest_cell": max(found.cells, default=0),
            "dashes": found.dashes,
            "curly_quotes": found.curly,
            "bold_labels": found.bold_labels,
            "participle_tails": len(found.tails),
        })

    density = (total_vocab / total_words * 1000) if total_words else 0.0
    mean = statistics.mean(sentences) if sentences else 0.0
    if density > args.max_vocab:
        failures.append(
            f"vocabulary density {density:.1f} hits per 1000 words over the limit of {args.max_vocab}"
        )
    if mean > args.max_mean:
        failures.append(f"mean sentence length {mean:.1f} words over the limit of {args.max_mean}")

    summary = {
        "pages": pages,
        "files": len(files),
        "words": total_words,
        "sentences": len(sentences),
        "mean_sentence": round(mean, 1),
        "longest_sentence": max(sentences, default=0),
        "vocabulary_hits": total_vocab,
        "vocabulary_per_1000_words": round(density, 1),
        "warnings": warnings,
        "failures": failures,
        "FAILURES": len(failures),
    }
    return summary, (1 if failures else 0)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Prose-register gate for explaining-code output.")
    parser.add_argument("targets", nargs="+", help="files or folders to check")
    parser.add_argument("--max-sentence", type=int, default=60)
    parser.add_argument("--max-mean", type=float, default=22.0)
    parser.add_argument("--max-cell", type=int, default=80)
    parser.add_argument("--max-page", type=int, default=1500)
    parser.add_argument("--max-vocab", type=float, default=2.0)
    parser.add_argument("--exclude", action="append", default=[], help="skip paths matching this glob")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("-q", "--quiet", action="store_true")
    args = parser.parse_args(argv)

    files = collect(args.targets, args.exclude)
    if not files:
        print("check_prose: no .html or .md file found in the given paths", file=sys.stderr)
        return 1

    summary, code = report(files, args)

    if args.json:
        print(json.dumps(summary, indent=2, sort_keys=True))
        return code

    if not args.quiet:
        print(f"files {summary['files']}  words {summary['words']}  sentences {summary['sentences']}")
        print(
            f"mean sentence {summary['mean_sentence']}w  longest {summary['longest_sentence']}w  "
            f"vocabulary {summary['vocabulary_per_1000_words']} per 1000w"
        )
        for page in summary["pages"]:
            print(
                f"  {page['path']}: {page['words']}w, longest sentence {page['longest_sentence']}w, "
                f"largest cell {page['largest_cell']}w, dashes {page['dashes']}, "
                f"bold labels {page['bold_labels']}"
            )
        print()
        for warning in summary["warnings"]:
            print(f"WARN: {warning}")
        for failure in summary["failures"]:
            print(f"FAIL: {failure}")

    print(f"FAILURES: {summary['FAILURES']}")
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
