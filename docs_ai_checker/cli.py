"""Command-line entry point: `docs-ai-checker answer-test` and `docs-ai-checker structure`."""

import argparse
import json
import sys
from pathlib import Path

from .answer_test import format_report, load_questions, run_answer_test
from .docs import load_docs
from .llm import DEFAULT_EFFORT, DEFAULT_MODEL, Claude, LLMError
from .structure import load_rules, run_structure_check


def log(message: str) -> None:
    """Progress goes to stderr so stdout stays clean for reports and JSON."""
    print(message, file=sys.stderr)


def write_json(data: dict, path: str | None) -> None:
    text = json.dumps(data, indent=2, ensure_ascii=False)
    if path:
        Path(path).write_text(text + "\n", encoding="utf-8")
        log(f"Wrote {path}")
    else:
        print(text)


def cmd_answer_test(args) -> int:
    pages = load_docs(args.docs)
    questions = load_questions(args.questions)
    claude = Claude(model=args.model, effort=args.effort)
    log(f"Testing {len(questions)} questions against {len(pages)} pages "
        f"({args.mode} mode, {args.model})...")

    report = run_answer_test(pages, questions, claude, mode=args.mode, progress=log)
    print(format_report(report))
    log(claude.usage.summary())
    if args.report:
        write_json(report, args.report)

    if args.min_accuracy is not None and report["accuracy"] < args.min_accuracy:
        log(f"Accuracy {report['accuracy']}% is below --min-accuracy {args.min_accuracy}%")
        return 1
    return 0


def cmd_structure(args) -> int:
    pages = load_docs(args.docs)
    rules = load_rules(args.rules)
    claude = None
    if rules["self_contained"]["enabled"] and not args.no_llm:
        claude = Claude(model=args.model, effort=args.effort)

    report = run_structure_check(pages, rules, claude, progress=log)
    write_json(report, args.output)
    s = report["summary"]
    log(f"{s['issues']} issues on {s['pages_with_issues']} of {s['pages']} pages.")
    if s["rules_skipped"]:
        log(f"Skipped (--no-llm): {', '.join(s['rules_skipped'])}")
    if claude:
        log(claude.usage.summary())
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="docs-ai-checker",
        description="Test how well a folder of Markdown docs answers questions when used by an AI.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    def add_common(p):
        p.add_argument("--docs", default="sample/docs", help="folder of .md files (default: sample/docs)")
        p.add_argument("--model", default=DEFAULT_MODEL, help=f"Claude model (default: {DEFAULT_MODEL})")
        p.add_argument("--effort", default=DEFAULT_EFFORT,
                       choices=["low", "medium", "high", "xhigh", "max"],
                       help=f"how hard Claude thinks (default: {DEFAULT_EFFORT})")

    p = sub.add_parser("answer-test", help="ask Claude the questions using only the docs, then grade the answers")
    add_common(p)
    p.add_argument("--questions", default="sample/questions.yaml",
                   help="YAML list of {question, expected} (default: sample/questions.yaml)")
    p.add_argument("--mode", default="full", choices=["full", "index"],
                   help="full: Claude reads every page (default). index: Claude picks ONE page "
                        "from the titles and descriptions and answers from it, like a retrieval agent")
    p.add_argument("--report", help="also write the full report as JSON to this file")
    p.add_argument("--min-accuracy", type=float, help="exit with status 1 if accuracy %% is below this")
    p.set_defaults(func=cmd_answer_test)

    p = sub.add_parser("structure", help="check each page against the structure rules and print JSON")
    add_common(p)
    p.add_argument("--rules", help="YAML file overriding the default rules (see sample/rules.yaml)")
    p.add_argument("--output", help="write the JSON to this file instead of stdout")
    p.add_argument("--no-llm", action="store_true", help="skip the Claude-based self_contained rule")
    p.set_defaults(func=cmd_structure)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (LLMError, FileNotFoundError, ValueError) as e:
        log(f"error: {e}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
