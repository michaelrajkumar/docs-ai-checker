"""Structure check: review each page against configurable rules."""

import copy
import re
from pathlib import Path

import yaml

from .docs import Page
from .llm import Claude, LLMError

DEFAULT_RULES = {
    "unique_title": {"enabled": True},
    "description": {"enabled": True, "max_length": 200},
    "no_relative_position": {"enabled": True, "words": ["above", "below"]},
    "self_contained": {"enabled": True},  # uses Claude
}

SELF_CONTAINED_INSTRUCTIONS = """\
You review one page of technical documentation. AI assistants often retrieve a
single page on its own, so each page must make sense without the pages around it.
Decide whether this page is a self-contained topic. Report a problem when the page:
- depends on context it does not give ("as mentioned earlier", "the previous step",
  "in the last section") instead of linking or restating it,
- uses a product-specific term or value it never explains or links to,
- covers several unrelated topics instead of one.
Do not report style, grammar, or "above"/"below" wording (checked separately).
Keep each problem to one sentence."""

SELF_CONTAINED_SCHEMA = {
    "type": "object",
    "properties": {
        "self_contained": {"type": "boolean"},
        "problems": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["self_contained", "problems"],
    "additionalProperties": False,
}


def load_rules(path: str | Path | None) -> dict:
    """Start from DEFAULT_RULES and apply any overrides from a YAML file."""
    rules = copy.deepcopy(DEFAULT_RULES)
    if path is None:
        return rules
    try:
        overrides = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as e:
        raise ValueError(f"{path} is not valid YAML.\n{e}")
    if not isinstance(overrides, dict):
        raise ValueError(f"{path}: expected rule names at the top level")
    for name, settings in overrides.items():
        if name not in rules:
            raise ValueError(f"{path}: unknown rule '{name}' (known: {', '.join(rules)})")
        if not isinstance(settings, dict):
            raise ValueError(f"{path}: settings for '{name}' must be a mapping")
        rules[name].update(settings)
    return rules


def issue(rule: str, message: str, line: int | None = None) -> dict:
    found = {"rule": rule, "message": message}
    if line is not None:
        found["line"] = line
    return found


def check_unique_titles(pages: list[Page]) -> dict[str, list[dict]]:
    by_title: dict[str, list[str]] = {}
    for p in pages:
        if p.title:
            by_title.setdefault(p.title.casefold(), []).append(p.path)

    found = {}
    for p in pages:
        if not p.title:
            found[p.path] = [issue("unique_title", "Page has no title (no 'title' in front matter and no '# ' heading).")]
            continue
        others = [path for path in by_title[p.title.casefold()] if path != p.path]
        if others:
            found[p.path] = [issue("unique_title", f"Title '{p.title}' is also used by: {', '.join(others)}.")]
    return found


def check_description(page: Page, max_length: int) -> list[dict]:
    if not page.description:
        return [issue("description", "No short description ('description' in front matter).")]
    if len(page.description) > max_length:
        return [issue("description",
                      f"Description is {len(page.description)} characters; keep it under {max_length}.")]
    return []


def check_relative_position(page: Page, words: list[str]) -> list[dict]:
    """Flag words like "above"/"below", which mean nothing when a page is read on its own."""
    if not words:
        return []
    pattern = re.compile(r"\b(" + "|".join(re.escape(w) for w in words) + r")\b", re.IGNORECASE)
    found = []
    in_code = False
    for offset, line in enumerate(page.body.splitlines()):
        if line.lstrip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        for match in pattern.finditer(line):
            found.append(issue(
                "no_relative_position",
                f"Uses '{match.group(1)}': \"{line.strip()}\". Link to or name the section instead.",
                line=page.body_start_line + offset,
            ))
    return found


def check_self_contained(page: Page, claude: Claude) -> list[dict]:
    system = [{"type": "text", "text": SELF_CONTAINED_INSTRUCTIONS}]
    prompt = f'<document path="{page.path}">\n{page.text.strip()}\n</document>'
    try:
        reply = claude.ask_json(system, prompt, SELF_CONTAINED_SCHEMA)
    except LLMError as e:
        return [issue("self_contained", f"Could not check: {e}")]
    if reply["self_contained"] and not reply["problems"]:
        return []
    problems = reply["problems"] or ["Claude judged the page not self-contained but gave no detail."]
    return [issue("self_contained", p) for p in problems]


def run_structure_check(pages: list[Page], rules: dict, claude: Claude | None, progress=print) -> dict:
    """Return {"pages": [...], "summary": {...}}. Pass claude=None to skip the Claude-based rule."""
    issues = {p.path: [] for p in pages}

    if rules["unique_title"]["enabled"]:
        for path, found in check_unique_titles(pages).items():
            issues[path].extend(found)

    skipped = []
    for i, page in enumerate(pages, start=1):
        if rules["description"]["enabled"]:
            issues[page.path] += check_description(page, rules["description"]["max_length"])
        if rules["no_relative_position"]["enabled"]:
            issues[page.path] += check_relative_position(page, rules["no_relative_position"]["words"])
        if rules["self_contained"]["enabled"]:
            if claude is None:
                skipped = ["self_contained"]
            else:
                progress(f"[{i}/{len(pages)}] self-contained check: {page.path}")
                issues[page.path] += check_self_contained(page, claude)

    page_reports = [{"file": p.path, "title": p.title, "issues": issues[p.path]} for p in pages]
    return {
        "pages": page_reports,
        "summary": {
            "pages": len(pages),
            "pages_with_issues": sum(1 for r in page_reports if r["issues"]),
            "issues": sum(len(r["issues"]) for r in page_reports),
            "rules_skipped": skipped,
        },
    }
