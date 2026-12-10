"""Answer test: can Claude answer the questions using only the docs?"""

from pathlib import Path

import yaml

from .docs import Page, docs_as_context
from .llm import Claude, LLMError

ANSWER_INSTRUCTIONS = """\
You answer questions about a product using ONLY the documentation below.
Do not use outside knowledge. If the documentation does not contain the answer,
say so plainly instead of guessing.
List in "citations" the path of every document you used, exactly as written in
its path attribute (for example "payments.md")."""

ANSWER_SCHEMA = {
    "type": "object",
    "properties": {
        "answer": {"type": "string"},
        "citations": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["answer", "citations"],
    "additionalProperties": False,
}

GRADER_INSTRUCTIONS = """\
You grade answers to questions about technical documentation.
Compare the candidate answer with the expected answer.
Mark it "correct" if it contains the facts of the expected answer and contradicts
none of them. Wording does not matter.
Mark it "wrong" if a key fact is missing, different, or contradicted.
Judge ONLY against the expected answer. Extra details that the expected answer
doesn't mention are fine, even if your own knowledge says otherwise: the
candidate may be repeating the documentation, and checking the docs themselves
is not your job.
If the expected answer says the documentation does not cover something, the
candidate is correct only if it also says the information is not available."""

GRADE_SCHEMA = {
    "type": "object",
    "properties": {
        "verdict": {"type": "string", "enum": ["correct", "wrong"]},
        "reason": {"type": "string"},
    },
    "required": ["verdict", "reason"],
    "additionalProperties": False,
}


def load_questions(path: str | Path) -> list[dict]:
    try:
        data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    except yaml.YAMLError as e:
        raise ValueError(f"{path} is not valid YAML. Quote values that contain ': '.\n{e}")
    if isinstance(data, dict):
        data = data.get("questions")
    if not isinstance(data, list) or not data:
        raise ValueError(f"{path}: expected a list of questions")
    questions = []
    for n, item in enumerate(data, start=1):
        if not isinstance(item, dict) or not item.get("question") or not item.get("expected"):
            raise ValueError(f"{path}: question #{n} needs 'question' and 'expected'")
        questions.append({
            "id": str(item.get("id", n)),
            "question": str(item["question"]).strip(),
            "expected": str(item["expected"]).strip(),
        })
    return questions


PICKER_INSTRUCTIONS = """\
You are an AI assistant looking things up in a documentation site. You can open
only ONE page to answer the question. Below is the site index: each page's path,
title and description. Choose the page most likely to contain the answer."""


def page_index(pages: list[Page]) -> str:
    """The title + description list an agent sees before opening a page (like llms.txt)."""
    return "\n".join(
        f"- {p.path}: {p.title or '(no title)'}: {p.description or '(no description)'}"
        for p in pages
    )


def run_answer_test(pages: list[Page], questions: list[dict], claude: Claude,
                    mode: str = "full", progress=print) -> dict:
    """Ask every question and grade the answers.

    mode "full":  Claude reads every page at once (best case for the docs).
    mode "index": Claude sees only the titles and descriptions, opens ONE page,
                  and answers from that page alone, as a retrieval-based agent
                  does. This mode exposes weak titles, missing descriptions and
                  pages that depend on other pages.
    """
    if mode not in ("full", "index"):
        raise ValueError(f"unknown mode '{mode}' (use full or index)")

    # In full mode the docs block is identical for every question, so it is
    # cached after the first request and later questions read it from the cache.
    full_system = [
        {"type": "text", "text": ANSWER_INSTRUCTIONS},
        {"type": "text", "text": docs_as_context(pages), "cache_control": {"type": "ephemeral"}},
    ]
    picker_system = [
        {"type": "text", "text": PICKER_INSTRUCTIONS},
        {"type": "text", "text": page_index(pages), "cache_control": {"type": "ephemeral"}},
    ]
    picker_schema = {
        "type": "object",
        "properties": {"path": {"type": "string", "enum": [p.path for p in pages]}},
        "required": ["path"],
        "additionalProperties": False,
    }
    grader_system = [{"type": "text", "text": GRADER_INSTRUCTIONS}]
    by_path = {p.path: p for p in pages}

    results = []
    for i, q in enumerate(questions, start=1):
        progress(f"[{i}/{len(questions)}] {q['question']}")
        result = {**q, "answer": None, "citations": [], "invalid_citations": [],
                  "verdict": "error", "reason": None}
        try:
            if mode == "index":
                picked = claude.ask_json(picker_system, q["question"], picker_schema)["path"]
                result["opened_page"] = picked
                answer_system = [
                    {"type": "text", "text": ANSWER_INSTRUCTIONS},
                    {"type": "text", "text": docs_as_context([by_path[picked]])},
                ]
            else:
                answer_system = full_system
            known_paths = {result["opened_page"]} if mode == "index" else set(by_path)

            reply = claude.ask_json(answer_system, q["question"], ANSWER_SCHEMA)
            result["answer"] = reply["answer"]
            result["citations"] = reply["citations"]
            result["invalid_citations"] = [c for c in reply["citations"] if c not in known_paths]

            grade = claude.ask_json(
                grader_system,
                f"Question:\n{q['question']}\n\n"
                f"Expected answer:\n{q['expected']}\n\n"
                f"Candidate answer:\n{reply['answer']}",
                GRADE_SCHEMA,
            )
            result["verdict"] = grade["verdict"]
            result["reason"] = grade["reason"]
        except LLMError as e:
            result["reason"] = str(e)
        results.append(result)

    correct = sum(r["verdict"] == "correct" for r in results)
    return {
        "mode": mode,
        "model": claude.model,
        "total": len(results),
        "correct": correct,
        "wrong": sum(r["verdict"] == "wrong" for r in results),
        "errors": sum(r["verdict"] == "error" for r in results),
        "accuracy": round(100 * correct / len(results), 1),
        "results": results,
    }


def field(label: str, text: str) -> str:
    """One labelled report field; continuation lines stay indented under the text."""
    indent = " " * 15
    body = "\n".join(line.strip() for line in text.strip().splitlines() if line.strip())
    return f"    {label:<11}" + body.replace("\n", "\n" + indent)


def format_report(report: dict) -> str:
    lines = []
    for r in report["results"]:
        mark = {"correct": "PASS", "wrong": "FAIL", "error": "ERROR"}[r["verdict"]]
        lines.append(f"[{mark}] {r['id']}. {r['question']}")
        lines.append(field("expected:", r["expected"]))
        if r.get("opened_page"):
            lines.append(field("opened:", r["opened_page"]))
        if r["answer"] is not None:
            lines.append(field("answer:", r["answer"]))
            lines.append(field("citations:", ", ".join(r["citations"]) or "(none)"))
        if r["invalid_citations"]:
            lines.append(field("!! bad cite:", "cited files Claude was not given: " + ", ".join(r["invalid_citations"])))
        if r["reason"]:
            lines.append(field("grader:", r["reason"]))
        lines.append("")
    lines.append(
        f"Accuracy: {report['accuracy']}%  "
        f"({report['correct']} correct, {report['wrong']} wrong, {report['errors']} errors, "
        f"{report['total']} questions, mode {report.get('mode', 'full')}, model {report['model']})"
    )
    return "\n".join(lines)
