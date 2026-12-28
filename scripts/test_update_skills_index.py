#!/usr/bin/env python3
"""Regression tests for scripts/update_skills_index.py."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from update_skills_index import extract_description


class ExtractDescriptionTests(unittest.TestCase):
    def extract(self, text):
        with tempfile.TemporaryDirectory() as tmp:
            skill_dir = os.path.join(tmp, "demo")
            os.makedirs(skill_dir)
            with open(os.path.join(skill_dir, "SKILL.md"), "w", encoding="utf-8") as f:
                f.write(text)
            return extract_description(skill_dir)

    def test_multiline_plain_scalar_with_inline_first_line(self):
        text = (
            "---\n"
            "name: demo\n"
            "description: Fetch any URL and convert it to markdown\n"
            "  using a CLI. Handles login and captcha.\n"
            "  Use when the user asks to save a page.\n"
            "version: 1.0.0\n"
            "metadata:\n"
            "  author: demo\n"
            "---\n"
            "# Body\n"
        )
        self.assertEqual(
            self.extract(text),
            "Fetch any URL and convert it to markdown using a CLI. "
            "Handles login and captcha. Use when the user asks to save a page.",
        )

    def test_multiline_plain_scalar_without_inline_value(self):
        text = (
            "---\n"
            "name: demo\n"
            "description:\n"
            "  React composition patterns that scale. Use when refactoring\n"
            "  components with boolean props.\n"
            "license: MIT\n"
            "---\n"
        )
        self.assertEqual(
            self.extract(text),
            "React composition patterns that scale. Use when refactoring "
            "components with boolean props.",
        )

    def test_block_scalar_is_not_truncated_and_stops_at_next_field(self):
        lines = ["word%04d" % i for i in range(250)]
        text = (
            "---\n"
            "name: demo\n"
            "description: >-\n"
            "  " + " ".join(lines[:125]) + "\n"
            "  " + " ".join(lines[125:]) + "\n"
            "version: 1.0.0\n"
            "metadata:\n"
            "  note: should-not-leak\n"
            "---\n"
        )
        desc = self.extract(text)
        self.assertEqual(desc, " ".join(lines))
        self.assertGreater(len(desc), 1000)
        self.assertNotIn("version", desc)
        self.assertNotIn("should-not-leak", desc)

    def test_literal_block_scalar_stops_at_next_field(self):
        text = (
            "---\n"
            "name: demo\n"
            "description: |\n"
            "  First line.\n"
            "  Second line.\n"
            "metadata:\n"
            "  author: demo\n"
            "---\n"
        )
        self.assertEqual(self.extract(text), "First line. Second line.")

    def test_single_line_plain_and_quoted_compatibility(self):
        plain = "---\nname: demo\ndescription: Plain single line.\nversion: 1\n---\n"
        quoted = '---\nname: demo\ndescription: "Quoted single line."\nversion: 1\n---\n'
        single = "---\nname: demo\ndescription: 'Quoted single line.'\nversion: 1\n---\n"
        self.assertEqual(self.extract(plain), "Plain single line.")
        self.assertEqual(self.extract(quoted), "Quoted single line.")
        self.assertEqual(self.extract(single), "Quoted single line.")


if __name__ == "__main__":
    unittest.main()
