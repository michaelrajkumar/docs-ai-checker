# docs-ai-checker

Measure how well your documentation answers questions when an AI reads it.

`docs-ai-checker` asks Claude your questions using only your Markdown docs,
grades every answer against the answer you expect, and checks each page for the
structure problems that make docs hard for AI agents to use.

## Result: real docs, before and after

I ran the tool on the [MkDocs](https://github.com/mkdocs/mkdocs) user
documentation (19 pages, BSD-2-Clause), with 20 questions a new user might ask.
Then I fixed the problems the structure check reported: every page got a
title and a one-line description. No answers were added.

| | Before | After |
|---|---|---|
| Structure issues | 90 | 70 |
| Answer accuracy, index mode (3 runs each) | **95%** in every run | **100%** in every run |
| Answer accuracy, full mode | 100% | 100% |

The accuracy gain is one question out of 20. The useful part is that the
report shows exactly why the agent got it wrong: it opened the wrong page,
because nothing in the index said where the answer was.

In **index mode** Claude works like a retrieval agent: it sees only the page
titles and descriptions, opens one page, and answers from that page alone.
Before the fix, the question *"What do I need to change so the built site
works when opened straight from the file system?"* failed in all three runs.
With no descriptions to go on, Claude opened the configuration reference
instead of the deployment page, which has the "Local Files" section. After the
fix, the deployment page's description mentions local files, and Claude opened
the right page every time.

In **full mode** Claude reads every page at once, so missing descriptions
don't matter: it scored 100% both times. The gap only shows when an agent has to
choose which page to read, and that is how most AI tools use documentation.

The run also found two problems in MkDocs' own docs:
- **Empty source pages.** The CLI and API reference pages are generated when
  the site is built, so the Markdown files hold no content at all. An agent
  reading the source repository finds nothing there.
- **Disputed statement.** One page says extra CSS is added "after the page
  content". The grader disagreed, from its own knowledge, with an answer that
  repeated this. That exposed a grader bug, fixed before the final runs (see
  [Design choices and limitations](#design-choices-and-limitations)).

Everything is in [`case-study/mkdocs/`](case-study/mkdocs/): the docs before
and after, the questions, and the raw results of every run.

## Quickstart (under 5 minutes)

You need Python 3.10+ and an [Anthropic API key](https://platform.claude.com/).

```bash
git clone https://github.com/michaelrajkumar/docs-ai-checker.git
cd docs-ai-checker
python3 -m venv .venv
.venv/bin/pip install -e .
export ANTHROPIC_API_KEY=your-api-key

.venv/bin/docs-ai-checker structure --no-llm   # instant, free: rule checks only
.venv/bin/docs-ai-checker answer-test          # about 2 minutes, roughly $0.25
```

With no options, both commands run on the bundled sample: "Kestrel Pay", a
fictional payments API (13 pages, 20 questions). The sample pages contain some
deliberate problems so the structure check has something to find.
`sample/docs-fixed` is the same set with those problems fixed:
`docs-ai-checker structure --docs sample/docs-fixed` reports 0 issues.

No API key? See [Sample output](#sample-output), or the full reports in
[`examples/`](examples/).

To test your own docs:

```bash
docs-ai-checker structure   --docs path/to/docs
docs-ai-checker answer-test --docs path/to/docs --questions my-questions.yaml --mode index
```

## How it works

**`answer-test`** reads `questions.yaml` (questions with expected answers).
For each question:

1. Claude answers using only the docs and lists the files it used.
2. A second Claude call grades the answer **correct** or **wrong** against the
   expected answer.
3. Citations of files Claude wasn't given are flagged.

The output is an accuracy % and a per-question report. There are two modes:

| Mode | What Claude gets | What it tests |
|---|---|---|
| `full` (default) | Every page at once | Is the answer in the docs at all? |
| `index` | Titles and descriptions only, then one page of its choice | Can an agent find the right page, and does that page stand on its own? |

**`structure`** checks every page against four rules and prints the issues as
JSON:

| Rule | Flags | Uses Claude |
|---|---|---|
| `unique_title` | A page with no title, or the same title as another page | No |
| `description` | No `description:` in the front matter, or one over `max_length` | No |
| `no_relative_position` | "above", "below" and similar words outside code blocks, which mean nothing when a page is read on its own | No |
| `self_contained` | A page that relies on context it doesn't give, uses unexplained terms, or mixes topics | Yes |

A page's title comes from `title:` in its YAML front matter, or else from its
first `# ` heading.

## Configuration reference

### `answer-test` options

| Option | Default | Description |
|---|---|---|
| `--docs` | `sample/docs` | Folder of `.md` files (searched recursively) |
| `--questions` | `sample/questions.yaml` | Questions file (format below) |
| `--mode` | `full` | `full` or `index` (see the table above) |
| `--report FILE` | none | Also save the full report as JSON |
| `--min-accuracy N` | none | Exit with status 1 if accuracy is below N%, for CI |
| `--model` | `claude-opus-5-5` | Claude model for answering and grading |
| `--effort` | `medium` | `low`, `medium`, `high`, `xhigh` or `max` |

### `structure` options

| Option | Default | Description |
|---|---|---|
| `--docs` | `sample/docs` | Folder of `.md` files |
| `--rules FILE` | built-in defaults | Rules file (format below) |
| `--output FILE` | stdout | Write the JSON here |
| `--no-llm` | off | Skip the `self_contained` rule; no API key needed |
| `--model`, `--effort` | as above | Used by `self_contained` |

### Questions file

```yaml
- id: refund-window          # optional; defaults to the position in the list
  question: How long after a payment can I still refund it?
  expected: Up to 180 days after the original payment.
```

Write the expected answer as the facts that must be present; wording doesn't
matter. To check that Claude admits gaps instead of inventing answers, include
a question the docs don't cover, with an expected answer like *"The
documentation does not say."*

### Rules file

Every rule is on by default. A rules file lists only what you change
([`sample/rules.yaml`](sample/rules.yaml) shows every setting):

```yaml
description:
  max_length: 150
no_relative_position:
  words: [above, below, previous section]
self_contained:
  enabled: false
```

## Sample output

From [`examples/answer-test-report.txt`](examples/answer-test-report.txt):

```
[PASS] max-amount. What is the maximum amount allowed for a single payment?
    expected:  The documentation does not say; no maximum payment amount is documented.
    answer:    The documentation doesn't say. It doesn't state any maximum (or minimum) ...
    citations: payments.md, overview.md, refunds.md
    grader:    The candidate says the documentation does not state a maximum payment amount ...

Accuracy: 100.0%  (20 correct, 0 wrong, 0 errors, 20 questions, mode full, model claude-opus-5-5)
```

From [`examples/structure-issues.json`](examples/structure-issues.json):

```json
{
  "file": "test-mode.md",
  "title": "Test mode",
  "issues": [
    {"rule": "self_contained",
     "message": "The page says test mode has a lower rate limit than live mode but never gives the limit or links to where it is documented."}
  ]
}
```

Progress messages go to stderr, so stdout holds only the report or JSON.

## Troubleshooting

| Problem | Fix |
|---|---|
| `ANTHROPIC_API_KEY is not set` | Export your key in the same shell: `export ANTHROPIC_API_KEY=your-api-key` |
| `The API key was rejected` | The key is wrong, revoked, or from another organization. Create a new one in the Claude Console. |
| `... is not valid YAML. Quote values that contain ': '` | YAML reads `a: b` inside a value as a new key. Wrap the value in single quotes. |
| `The docs are N characters, too large to send in one request` | Full mode sends every page at once. Test a subfolder, or use `--mode index`, which sends one page per question. |
| `Rate limited, even after the SDK's retries` | Wait a minute and run again. The SDK already retries twice with backoff. |
| A question fails but the answer looks right | Read the `grader:` line in the report. Expected answers that are vague or include extra facts cause false failures. |
| Scores change slightly between runs | Normal for model output. Run 2–3 times before deciding on a change (see below). |
| `no .md files found` | `--docs` must point to the folder that contains the Markdown files. |

## Design choices and limitations

- **Whole folder in one request (full mode).** That keeps the test about the
  docs rather than a retrieval pipeline. Very large doc sets won't fit. The
  tool stops with an error rather than cutting pages, because a silently
  truncated test would give a misleading score.
- **Index mode is a simple retrieval model.** Real agents may open several
  pages or use search. Index mode is a strict lower bound: one page, chosen
  from titles and descriptions.
- **The same model answers and grades.** The grader is told to judge only
  against the expected answer and to ignore its own beliefs about extra
  details. An early version used outside knowledge: it failed an answer for
  repeating what the MkDocs docs say about CSS placement. That instruction was
  added before the final case-study runs. A grader can still be lenient with
  phrasing like its own, so read the `reason` lines and spot-check.
- **Pass/fail only.** A vague answer that isn't wrong can still pass.
- **Scores depend on the questions.** The Kestrel sample scores 100% because
  its questions are straightforward and the docs were written for them. That
  shows the tool works, not that the docs are good. Use questions real users
  ask, including ones the docs don't cover.
- **Runs are not perfectly repeatable.** That's why the case study reports
  three runs per condition. Decide on trends and on failing answers, not on
  one percentage point.
- **Citations are checked against the files Claude was given,** not against
  the content. The tool doesn't verify that a cited page supports the answer.
- **Kept simple on purpose:** questions run one at a time, and only Markdown
  with YAML front matter is supported.

## Cost

With `claude-opus-5-5` at `medium` effort:

| Run | Approximate cost |
|---|---|
| Sample, `answer-test`, full mode (20 questions, 40 requests) | $0.25 |
| Sample, `structure` with `self_contained` | $0.06 |
| MkDocs case study (284 KB of docs), full mode | $1.20 |
| MkDocs case study, index mode (60 requests) | $1.20 |

In full mode the docs are prompt-cached, so after the first question they're
read from the cache at a fraction of the price. Token totals are printed at the
end of every run. Requests also opt in to the API's server-side refusal
fallback (`fallbacks: "default"`): a request the model declines for policy
reasons is retried on a fallback model instead of failing that question.

## For AI agents

- [`llms.txt`](llms.txt) is a short index of this repository for language models.
- [`SKILL.md`](SKILL.md) is an Agent Skill that teaches an AI coding agent when
  and how to run this tool and how to read its output.

## Development

```bash
.venv/bin/python -m unittest discover tests   # offline, no API key needed
```

```
docs_ai_checker/
  cli.py          argument parsing and the two commands
  docs.py         loads .md files and front matter, builds the context
  llm.py          the only module that calls the Claude API
  answer_test.py  questions, answering (full/index), grading, report
  structure.py    the structure rules
sample/           Kestrel Pay: docs, fixed docs, 20 questions, rules.yaml
case-study/       MkDocs before/after docs, questions and raw results
examples/         output of a real run on the sample
tests/            offline tests
```

## License

MIT, see [LICENSE](LICENSE). The MkDocs documentation in
`case-study/mkdocs/` is © Tom Christie and is redistributed under its
BSD-2-Clause license, included as
[`case-study/mkdocs/LICENSE-mkdocs.txt`](case-study/mkdocs/LICENSE-mkdocs.txt).
