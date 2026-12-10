---
name: docs-ai-checker
description: Measure how well a folder of Markdown documentation works for AI. Use when someone wants to know whether an AI assistant can answer questions from their docs, wants to find pages that confuse AI agents, or wants to check that a docs change actually helped. Runs answer tests (accuracy against expected answers) and per-page structure checks.
---

# Checking docs with docs-ai-checker

## When to use this

- "Can an AI answer questions from our docs?" → run an **answer test**.
- "What's wrong with our docs structure for AI or search?" → run a **structure check**.
- "Did my docs change help?" → run the answer test in **index mode** before and after the change, 2–3 times each, and compare.

Don't use it for docs that aren't Markdown, or for checking whether the docs are factually correct. It tests whether the docs *contain* and *expose* answers, not whether those answers are true.

## Setup

```bash
python3 -m venv .venv && .venv/bin/pip install -e .
export ANTHROPIC_API_KEY=...   # ask the user; never write a key into a file in the repo
```

## Structure check (free, start here)

```bash
.venv/bin/docs-ai-checker structure --docs <folder> --no-llm --output issues.json
```

Then, if the user agrees to the API cost (about $0.005 per page), run it without `--no-llm` to add the `self_contained` rule.

Reading the output:
- `description` issues matter most for AI retrieval: agents choose pages by title and description.
- `unique_title` issues make two pages indistinguishable in an index.
- `no_relative_position` issues ("see below") break when a page is read on its own.
- `self_contained` issues name the specific missing context. Quote them to the user.

## Answer test

1. Get or write a questions file: real user questions, each with the facts the answer must contain:
   ```yaml
   - question: How long after a payment can I still refund it?
     expected: Up to 180 days after the original payment.
   ```
   Check every expected answer against the docs yourself. A wrong expected answer produces a false failure. Include one question the docs don't cover, with `expected: The documentation does not say.`
2. Tell the user the approximate cost first: about $0.25 per 20 questions on small docs, and more for large doc sets in full mode.
3. Run:
   ```bash
   .venv/bin/docs-ai-checker answer-test --docs <folder> --questions q.yaml --mode index --report report.json
   ```
   Use `--mode full` to ask "is the answer anywhere in the docs?" and `--mode index` to ask "can an agent find it?".

## Interpreting results

- For each failure, read the `opened:` (index mode), `answer:` and `grader:` lines before blaming the docs. A failure can be the docs, a vague expected answer, or the grader.
- Index-mode failures where the wrong page was `opened` point to a title or description problem. Fix the description of the page that *should* have been opened.
- Full-mode failures mean the answer is missing from the docs or contradicted by them.
- Scores vary slightly between runs. Don't report a one-run change of 5% as a result. Repeat runs and report the range.

## Rules for changes

- Fix structure, not answers: improve titles, descriptions and self-contained wording. Don't add the test questions' answers to the docs just to raise the score.
- Report results honestly, including no change. A flat result is useful information.
