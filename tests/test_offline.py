"""Tests that need no API key. Run with: python -m unittest discover tests"""

import tempfile
import unittest
from pathlib import Path

from docs_ai_checker.answer_test import load_questions
from docs_ai_checker.docs import load_docs, split_front_matter
from docs_ai_checker.structure import DEFAULT_RULES, load_rules, run_structure_check

SAMPLE = Path(__file__).resolve().parent.parent / "sample"


def write(folder: Path, name: str, text: str) -> None:
    (folder / name).write_text(text, encoding="utf-8")


class FrontMatterTests(unittest.TestCase):
    def test_reads_front_matter_and_body_line(self):
        meta, body, start = split_front_matter("---\ntitle: A\ndescription: B\n---\n\n# A\n")
        self.assertEqual(meta, {"title": "A", "description": "B"})
        self.assertEqual(start, 5)
        self.assertIn("# A", body)

    def test_no_front_matter(self):
        meta, body, start = split_front_matter("# Just a heading\n")
        self.assertEqual((meta, start), ({}, 1))

    def test_title_falls_back_to_heading(self):
        with tempfile.TemporaryDirectory() as d:
            write(Path(d), "a.md", "# Heading title\n\nText.\n")
            self.assertEqual(load_docs(d)[0].title, "Heading title")


class StructureRuleTests(unittest.TestCase):
    def check(self, files: dict[str, str]) -> dict:
        with tempfile.TemporaryDirectory() as d:
            for name, text in files.items():
                write(Path(d), name, text)
            report = run_structure_check(load_docs(d), load_rules(None), claude=None, progress=lambda m: None)
        return {p["file"]: [i["rule"] for i in p["issues"]] for p in report["pages"]}

    def test_clean_page_has_no_issues(self):
        issues = self.check({"a.md": "---\ntitle: A\ndescription: About A.\n---\nText.\n"})
        self.assertEqual(issues["a.md"], [])

    def test_duplicate_titles(self):
        page = "---\ntitle: Same\ndescription: d\n---\nText.\n"
        issues = self.check({"a.md": page, "b.md": page})
        self.assertEqual(issues["a.md"], ["unique_title"])
        self.assertEqual(issues["b.md"], ["unique_title"])

    def test_missing_and_long_description(self):
        issues = self.check({
            "a.md": "---\ntitle: A\n---\nText.\n",
            "b.md": f"---\ntitle: B\ndescription: {'x' * 250}\n---\nText.\n",
        })
        self.assertEqual(issues["a.md"], ["description"])
        self.assertEqual(issues["b.md"], ["description"])

    def test_above_below_flagged_with_line_but_not_in_code(self):
        text = "---\ntitle: A\ndescription: d\n---\nSee the table below.\n```\nabove\n```\n"
        with tempfile.TemporaryDirectory() as d:
            write(Path(d), "a.md", text)
            report = run_structure_check(load_docs(d), load_rules(None), claude=None, progress=lambda m: None)
        found = report["pages"][0]["issues"]
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["line"], 5)

    def test_self_contained_skipped_without_claude(self):
        with tempfile.TemporaryDirectory() as d:
            write(Path(d), "a.md", "---\ntitle: A\ndescription: d\n---\nText.\n")
            report = run_structure_check(load_docs(d), load_rules(None), claude=None, progress=lambda m: None)
        self.assertEqual(report["summary"]["rules_skipped"], ["self_contained"])

    def test_rules_file_overrides_and_rejects_unknown(self):
        with tempfile.TemporaryDirectory() as d:
            write(Path(d), "r.yaml", "description:\n  max_length: 50\n")
            rules = load_rules(Path(d) / "r.yaml")
            self.assertEqual(rules["description"], {"enabled": True, "max_length": 50})
            self.assertEqual(DEFAULT_RULES["description"]["max_length"], 200)  # defaults untouched
            write(Path(d), "bad.yaml", "no_such_rule: {}\n")
            with self.assertRaises(ValueError):
                load_rules(Path(d) / "bad.yaml")


class IndexModeTests(unittest.TestCase):
    def test_page_index_shows_missing_title_and_description(self):
        from docs_ai_checker.answer_test import page_index
        with tempfile.TemporaryDirectory() as d:
            write(Path(d), "a.md", "---\ntitle: A\ndescription: About A.\n---\nText.\n")
            write(Path(d), "b.md", "No heading here.\n")
            index = page_index(load_docs(d))
        self.assertIn("- a.md: A: About A.", index)
        self.assertIn("- b.md: (no title): (no description)", index)

    def test_unknown_mode_rejected(self):
        from docs_ai_checker.answer_test import run_answer_test
        with self.assertRaises(ValueError):
            run_answer_test([], [], claude=None, mode="bogus")

    def test_bad_questions_yaml_gives_clear_error(self):
        with tempfile.TemporaryDirectory() as d:
            write(Path(d), "q.yaml", "- question: a: b\n  expected: x\n")
            with self.assertRaisesRegex(ValueError, "not valid YAML"):
                load_questions(Path(d) / "q.yaml")


class SampleTests(unittest.TestCase):
    def test_sample_has_20_questions(self):
        self.assertEqual(len(load_questions(SAMPLE / "questions.yaml")), 20)

    def test_sample_planted_issues(self):
        pages = load_docs(SAMPLE / "docs")
        report = run_structure_check(pages, load_rules(SAMPLE / "rules.yaml"), claude=None, progress=lambda m: None)
        issues = {p["file"]: {i["rule"] for i in p["issues"]} for p in report["pages"]}
        self.assertEqual(issues["pagination.md"], {"description"})
        self.assertEqual(issues["webhook-events.md"], {"unique_title"})
        self.assertEqual(issues["webhooks.md"], {"unique_title", "no_relative_position"})
        self.assertEqual(issues["idempotency.md"], {"no_relative_position"})
        self.assertEqual(issues["payments.md"], set())


if __name__ == "__main__":
    unittest.main()
