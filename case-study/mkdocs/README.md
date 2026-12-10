# Case study: MkDocs documentation

Can an AI agent answer new users' questions from the
[MkDocs](https://github.com/mkdocs/mkdocs) docs, and does fixing the problems
`docs-ai-checker structure` reports make any difference?

## Setup

- **Docs:** the Markdown files from MkDocs' `docs/` folder at commit `2862536`
  (19 pages, 284 KB), copied unchanged into [`docs-before/`](docs-before/).
- **Questions:** [`questions.yaml`](questions.yaml) holds 20 questions a new
  MkDocs user might ask. I checked every expected answer against the docs. One
  question (password protection) is deliberately not covered by the docs.
- **Model:** `claude-opus-5-5`, effort `medium`.

## The change

`structure --no-llm` on the original docs: **90 issues**.
- No page has a description (19).
- One page has no title (1).
- 70 uses of "above" or "below" (70).

[`docs-after/`](docs-after/) fixes only the titles and descriptions. It adds
YAML front matter with a `title` and a one-line `description` that summarizes
each page's sections. Nothing else changed: no answers were added, and the
"above"/"below" wording was left alone. Result: **70 issues**.

Two descriptions say plainly that the page is a placeholder. `cli.md` and
`api.md` are generated from code when the site is built, so their Markdown
source has no content. A description that promised a command reference would
send agents to an empty page.

## Results

| Mode | Before | After |
|---|---|---|
| index, run 1 | 95% | 100% |
| index, run 2 | 95% | 100% |
| index, run 3 | 95% | 100% |
| full | 100% | 100% |

**What changed:** the question *file-system* ("What do I need to change so the
built site works when opened straight from the file system?") failed in every
before run. With only titles to go on, Claude opened
`user-guide/configuration.md`, found `use_directory_urls`, and missed that the
search plugin must also be disabled. That fact is in the "Local Files" section
of `user-guide/deploying-your-docs.md`. After the fix, that page's description
mentions local files (file://), and Claude opened it in all three runs.

**Full mode** found every answer both times. All the facts were in the docs
all along; the problem was finding the right page.

**A grader bug found on the way.** In an earlier round, the grader failed an
answer that correctly repeated `customizing-your-theme.md` ("extra CSS ... added
to the generated HTML document after the page content"). The grader believed
otherwise from its own knowledge. The grader is now told to judge only against
the expected answer. All index-mode results, and the after-full run, come from
runs after that fix. The before-full run was made with the earlier, stricter
grader and still scored 100%.

## Files

| Path | Contents |
|---|---|
| `docs-before/`, `docs-after/` | The docs as tested |
| `questions.yaml` | The 20 questions and expected answers |
| `results/{before,after}-{index,full}-N.{txt,json}` | Report and JSON for each run |
| `results/structure-{before,after}.json` | `structure --no-llm` output |
| `LICENSE-mkdocs.txt` | MkDocs' BSD-2-Clause license, which covers the docs copied here |

Reproduce:

```bash
docs-ai-checker structure   --docs case-study/mkdocs/docs-before --no-llm
docs-ai-checker answer-test --docs case-study/mkdocs/docs-before \
    --questions case-study/mkdocs/questions.yaml --mode index
```

Then repeat both commands with `docs-after`.
