import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import sentences as s  # noqa: E402


class Split(unittest.TestCase):
    def same(self, *parts, sep=""):
        self.assertEqual(s.split_sentences(sep.join(parts)), list(parts))

    def test_chinese(self):
        self.same("第一句。", "第二句！", "第三句？", "没有标点的结尾")

    def test_chinese_quotes(self):
        self.same('他说："看不懂。"', "然后走了。")
        self.same('追问"是哪四个？""为什么？""所以呢？"，既能让它说完，也是核查。', "下一句。")
        self.same('他问"为什么？"的时候没人回答。', "下一句。")
        self.same('我看不懂。', '"四个维度"是什么？')

    def test_chinese_brackets(self):
        self.same("改写之后（位置在第42行。设置在第118行。）放到最后。", "下一句。")

    def test_bold(self):
        self.same("**第一，它只会加。**", "第二句。", "**第三句。**")

    def test_english(self):
        self.same("It failed.", "Why?", "Nobody knows!", sep=" ")

    def test_not_boundaries(self):
        self.same("Gopen, G. D., & Swan, J. A. wrote it, e.g. in 1990.", "Next one.", sep=" ")
        self.same("McNamara et al. (1996) found 5.4 points.", "Next one.", sep=" ")
        self.same("Open `a.py. B` or https://example.com/a?b=C. Then", sep=" ")

    def test_mixed(self):
        self.same("McNamara et al. 发现了这一点。", "退信约 3.5%。", "See `mailer.py`.")


class Blocks(unittest.TestCase):
    def test_kinds(self):
        text = "# Title\n\nOne.\nTwo.\n\n> - a\n> - b\n\n| x | y |\n|---|---|\n| 1 | 2 |\n\n```\ncode. Not split.\n```\n"
        self.assertEqual([b[0] for b in s.parse_blocks(text)],
                         ["heading", "paragraph", "list", "table", "code"])
        self.assertEqual(len(s.units(text)), 1 + 2 + 2 + 2 + 1)

    def test_loose_list_is_one_block(self):
        self.assertEqual(s.parse_blocks("1. a\n\n2. b\n"), [("list", ["a", "b"])])

    def test_wrapped_lines(self):
        self.assertEqual(s.parse_blocks("one\ntwo"), [("paragraph", ["one two"])])
        self.assertEqual(s.parse_blocks("一行\n两行"), [("paragraph", ["一行两行"])])

    def test_no_text_lost(self):
        text = "第一句。Second one. \"Third?\" **Fourth.** 第五句（六。七。）八。"
        strip = lambda t: "".join(t.split())
        self.assertEqual(strip("".join(s.split_sentences(text))), strip(text))


class Check(unittest.TestCase):
    text = "First point. Second point.\n\nThird point."

    def lines(self, rows, paragraphs=False):
        ids = [u[0] for u in s.units(self.text, paragraphs)]
        return "\n".join("%s | %s" % (i, r) for i, r in zip(ids, rows))

    def test_clean(self):
        rows = ["Q1 | start | - | same: p. 2", "Q1 | cause | - | same: original line 3", "Q2 | result | - | n/a"]
        self.assertEqual(s.check(self.text, self.lines(rows), "sentence")[0], 0)

    def test_flags(self):
        rows = ["Q1 | start | - | same: p. 1", "none | none | \"point\" | size dropped", "Q1 | restatement | - | same: p. 1"]
        code, report = s.check(self.text, self.lines(rows), "sentence")
        self.assertEqual(code, 1)
        for part in ("2 flagged", "none of the reader", "no clear link", 'unclear: "point"', "size dropped", "repeats"):
            self.assertIn(part, report)

    def test_missing(self):
        code, report = s.check(self.text, self.lines(["Q1 | start | - | same: p. 1"]), "sentence")
        self.assertEqual(code, 2)
        self.assertIn("1 of 3", report)

    def test_only_changed_sentences_need_new_answers(self):
        self.text = "One. Two. Three.\n\nFour. Five."
        old = self.lines(["Q1 | start | - | same: p. 1"] * 5)
        # Changing "Two" affects it and the sentence that follows it.
        code, report = s.check("One. Other. Three.\n\nFour. Five.", old, "sentence")
        self.assertEqual(code, 2)
        self.assertIn("3 of 5", report)
        # A new paragraph leaves the sentences after it alone, except the next.
        code, report = s.check("New.\n\n" + self.text, old, "sentence")
        self.assertIn("4 of 6", report)

    def test_repeated_sentences_get_different_ids(self):
        ids = [u[0] for u in s.units("Yes. Yes. Yes. Yes.")]
        self.assertEqual(len(set(ids)), 4)

    def test_headings_are_not_paragraphs(self):
        self.assertEqual(len(s.units("# Title\n\nText.", True)), 1)

    def test_list_items_need_no_link(self):
        self.text = "- a\n- b"
        self.assertEqual(s.check(self.text, self.lines(["Q1 | n/a | - | same: p. 1"] * 2), "sentence")[0], 0)

    def test_invalid(self):
        for rows in (["Q1 | maybe | - | same: p. 1"] * 3, ["Q1 | start"] * 3, ["Q1 | start | | same: p. 1"] * 3,
                     ["Q1 | start | - | same"] * 3):
            self.assertEqual(s.check(self.text, self.lines(rows), "sentence")[0], 2)
        self.assertEqual(s.check("", "", "sentence")[0], 2)

    def test_select_and_paragraph(self):
        rows = ["keep | Q1", "drop | not needed", "keep | Q2"]
        code, report = s.check(self.text, self.lines(rows), "select")
        self.assertEqual(code, 0)
        self.assertIn("Kept 2, dropped 1", report)
        rows = ["a point | Q1 | start", "several | Q2 | none"]
        code, report = s.check(self.text, self.lines(rows, True), "paragraph")
        self.assertEqual(code, 1)
        self.assertIn("more than one thing", report)

    def test_same_needs_evidence(self):
        code, report = s.check(self.text, self.lines(["Q1 | start | - | same"] * 3), "sentence")
        self.assertEqual(code, 2)
        self.assertIn("what you compared it with", report)
        code, report = s.check(self.text, self.lines(["Q1 | start | - | same:"] * 3), "sentence")
        self.assertEqual(code, 1)


class Brief(unittest.TestCase):
    text = "# Plan\n\nThe CV test shows bias. The vote game too.\n"

    def test_text_is_given_whole_and_alone(self):
        out = s.brief(self.text)
        self.assertIn("-----BEGIN TEXT-----\n# Plan\n\nThe CV test shows bias. The vote game too.\n-----END TEXT-----", out)
        self.assertNotIn("asked these questions", out)
        self.assertIn("4. Verdict", out)
        self.assertIn("Do not open files", out)

    def test_questions_are_numbered_verbatim(self):
        out = s.brief(self.text, "What did they test?\n\n为什么要比较？\n")
        self.assertIn("1. What did they test?\n2. 为什么要比较？", out)
        self.assertIn("4. The reader's questions", out)
        self.assertIn("5. Verdict", out)

    def test_command(self):
        import tempfile, io, contextlib
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "draft.md"
            f.write_text(self.text, encoding="utf-8")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                self.assertEqual(s.main(["brief", str(f)]), 0)
            self.assertEqual(buf.getvalue(), s.brief(self.text))
            (Path(d) / "empty.md").write_text("", encoding="utf-8")
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(s.main(["brief", str(Path(d) / "empty.md")]), 2)


if __name__ == "__main__":
    unittest.main()
