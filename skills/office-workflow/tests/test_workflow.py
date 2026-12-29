import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import office as app


class Workflow(unittest.TestCase):
    def test_fonts_missing_dependencies(self):
        with patch.dict("os.environ", {"PATH": ""}):
            result = app.font_probe.probe()
        self.assertEqual(result["status"], "unavailable")
        self.assertIn("pdffonts", result["missing"])

    def test_fonts_conversion_must_produce_a_pdf(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            self.assertRaisesRegex(ValueError, "FONT_PROBE_NO_PDF"),
        ):
            app.font_probe.render(Path(tmp), "/usr/bin/true", {})

    def test_fodt_detection_requires_xml_declaration(self):
        # Without it LibreOffice can import the XML as spreadsheet data.
        self.assertTrue(app.font_probe.sample().startswith("<?xml "))

    def test_font_substitution_and_embedding(self):
        listing = """name type encoding emb sub uni object ID
--- --- --- --- --- --- --- ---
AAAAAA+PingFangSC-Regular Type 1 Builtin yes yes yes 35 0
BAAAAA+HelveticaNeue TrueType WinAnsi no no yes 20 0
CAAAAA+LiberationSerif TrueType WinAnsi yes yes yes 26 0"""
        missing = app.font_probe.missing_fonts(listing)
        self.assertNotIn("PingFang SC", missing)
        self.assertIn("Helvetica Neue", missing)
        self.assertIn("Times New Roman", missing)

    def setUp(self):
        self.doc = app.blank(
            {"font": "SimSun", "western": "Times New Roman", "size": 12}
        )

    def test_template_preserves_styles_and_splits_fields(self):
        data = self.doc["word/document.xml"]
        self.doc["word/document.xml"] = data.replace(
            b"{{Body}}", b"{{Bo</w:t></w:r><w:r><w:t>dy}}"
        )
        before = self.doc["word/styles.xml"]
        app.fill(self.doc, {"Body": "Alpha & Beta"}, {"creator": "{{Name}}"})
        self.assertIn(b"Alpha &amp; Beta", self.doc["word/document.xml"])
        self.assertEqual(before, self.doc["word/styles.xml"])
        self.assertIn(b"{{Name}}", self.doc["docProps/core.xml"])
        self.assertIn(b"document.main+xml", self.doc["[Content_Types].xml"])
        app.fill(self.doc, {"Name": "Example"}, {})
        self.assertFalse(app.pending(self.doc))

    def test_repeated_bound_control(self):
        control = """<w:sdt><w:sdtPr><w:tag w:val="Title"/><w:dataBinding w:storeItemID="{ID}" w:xpath="/t:root[1]/t:title[1]" w:prefixMappings="xmlns:t='urn:test'"/></w:sdtPr><w:sdtContent><w:r><w:t>old</w:t></w:r></w:sdtContent></w:sdt>"""
        self.doc["word/document.xml"] = self.doc["word/document.xml"].replace(
            b"<w:body>", ("<w:body><w:p>" + control * 2 + "</w:p>").encode()
        )
        self.doc["customXml/itemProps2.xml"] = (
            b'<ds:datastoreItem xmlns:ds="http://schemas.openxmlformats.org/officeDocument/2006/customXml" ds:itemID="{ID}"/>'
        )
        self.doc["customXml/item2.xml"] = (
            b'<root xmlns="urn:test"><title>old</title></root>'
        )
        self.doc["customXml/_rels/item2.xml.rels"] = (
            b'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="r1" Target="itemProps2.xml" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/customXmlProps"/></Relationships>'
        )
        app.fill(self.doc, {"Title": "New"}, {})
        self.assertEqual(self.doc["word/document.xml"].count(b">New<"), 2)
        self.assertIn(b">New<", self.doc["customXml/item2.xml"])

    def test_missing_required(self):
        self.assertIn("Body", app.pending(self.doc))
        with self.assertRaises(ValueError):
            app.fill(self.doc, {"Unknown": "should not disappear"}, {})

    def test_lint(self):
        data = self.doc["word/document.xml"].replace(
            b"{{Body}}", '中文</w:t></w:r><w:r><w:t>"例"\u00a0\u200b'.encode()
        )
        self.doc["word/document.xml"] = data
        hits = app.lint(self.doc)
        self.assertEqual(
            [x["codepoint"] for x in hits], ["U+0022", "U+0022", "U+00A0", "U+200B"]
        )
        self.assertEqual(hits[0]["location"]["run"], 2)
        self.assertNotIn("中文", str(hits))

    def test_directional_quotes_and_protected_prose(self):
        app.fill(self.doc, {"Body": "“中文 Python”与「示例」"}, {})
        before = self.doc[app.MAIN]
        self.assertFalse(app.lint(self.doc, fix=True))
        self.assertEqual(before, self.doc[app.MAIN])
        self.doc[app.MAIN] = before.replace("示例」".encode(), "示例』".encode())
        self.assertTrue(
            any(
                h["rule"] == "TYPO_QUOTE_PAIR" and h["reason"]
                for h in app.lint(self.doc)
            )
        )

    def test_protected_and_fix(self):
        data = self.doc["word/document.xml"].replace(
            b"{{Body}}", "中文 Python".encode()
        )
        self.doc["word/document.xml"] = data.replace(
            b"<w:p>", b'<w:p><w:pPr><w:pStyle w:val="Code"/></w:pPr>'
        )
        self.assertFalse(app.lint(self.doc, fix=True))
        self.doc["word/document.xml"] = data
        app.lint(self.doc, fix=True)
        self.assertIn("中文Python".encode(), self.doc["word/document.xml"])

    def test_wrong_structure(self):
        self.doc["word/document.xml"] = self.doc["word/document.xml"].replace(
            b"<w:body>", b"<w:body><w:invalid/>"
        )
        self.assertTrue(any(x["rule"] == "XSD" for x in app.structure(self.doc)))

    def test_missing_part(self):
        del self.doc["word/styles.xml"]
        self.assertTrue(any(x["rule"] == "REL" for x in app.structure(self.doc)))

    def test_review_receipt_binds_input(self):
        with self.assertRaises(ValueError):
            app.confirm(self.doc, "not-reviewed")

    def test_bound_placeholder_not_identical_to_tag(self):
        ctrl = b'<w:sdt><w:sdtPr><w:tag w:val="Author"/></w:sdtPr><w:sdtContent><w:r><w:t>{{Name}}</w:t></w:r></w:sdtContent></w:sdt>'
        self.doc["word/document.xml"] = self.doc["word/document.xml"].replace(
            b"<w:body>", b"<w:body><w:p>" + ctrl + b"</w:p>"
        )
        app.fill(self.doc, {"Name": "Sample", "Body": "test"}, {})
        self.assertFalse(app.pending(self.doc))

    def test_avoid_code(self):
        app.fill(self.doc, {"Body": 'print("中文 Python")'}, {})
        self.assertEqual(app.lint(self.doc, fix=True), [])

    def test_two_paragraphs(self):
        app.fill(self.doc, {"Body": "第一段\n第二段"}, {})
        self.assertEqual(len(list(app.xml(self.doc[app.MAIN]).iter(app.W + "p"))), 2)

    def test_block_unfilled_identity_control_and_body(self):
        with self.assertRaisesRegex(ValueError, "UNFILLED"):
            app.ready(self.doc)
        app.fill(self.doc, {"Body": "实验内容"}, {})
        app.ready(self.doc)

    def test_only_named_private_slots(self):
        app.fill(self.doc, {"Body": "标题{{MissingTitle}}"}, {})
        with self.assertRaisesRegex(ValueError, "UNFILLED"):
            app.ready(self.doc)

    def test_partial_redaction_blocked(self):
        for text in (
            "作者{{Name}} 学号：1234567",
            "邮箱 test@example.org",
            "姓名：张三",
        ):
            doc = self.doc.copy()
            app.fill(doc, {"Body": text}, {})
            with self.assertRaisesRegex(ValueError, "PRIVATE"):
                app.ready(doc)

    def test_draft_defaults_to_placeholders(self):
        control = b'<w:sdt><w:sdtPr><w:tag w:val="StudentID"/><w:showingPlcHdr/></w:sdtPr><w:sdtContent><w:r><w:t>old</w:t></w:r></w:sdtContent></w:sdt>'
        self.doc[app.MAIN] = self.doc[app.MAIN].replace(
            b"<w:body>", b"<w:body><w:p>" + control + b"</w:p>"
        )
        app.draft(self.doc, {"Body": "test"}, {})
        app.ready(self.doc)
        self.assertEqual(app.pending(self.doc), ["Name", "StudentID"])
        self.assertNotIn(b">old<", self.doc[app.MAIN])
        app.fill(self.doc, {"Name": "Demo", "StudentID": "12345"}, {})
        self.assertEqual(app.pending(self.doc), [])

    def test_private_input_rejected(self):
        with self.assertRaisesRegex(ValueError, "PRIVATE"):
            app.draft(self.doc, {"Body": "test", "StudentID": "123456"}, {})

    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "original.docx"
            f.write_bytes(b"original")
            with self.assertRaises(FileExistsError):
                app.write(f, b"replacement")
            self.assertEqual(f.read_bytes(), b"original")

    def test_cli_error_is_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "draft.docx"
            f.write_bytes(app.package(self.doc))
            rec = Path(tmp) / "receipt.json"
            rec.write_text('{"document":"different"}')
            r = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    app.__file__,
                    "final",
                    f,
                    Path(tmp) / "out.docx",
                    "--receipt",
                    rec,
                    "--pdf",
                    f,
                    "--profile",
                    f,
                    "--reviewed",
                ],
                check=False,
                capture_output=True,
            )
            self.assertEqual(r.returncode, 2)
            self.assertEqual(json.loads(r.stdout)["status"], "blocked")
            self.assertFalse(r.stderr)

    def test_real_sdk_if_built(self):
        if not app.DLL.exists():
            self.skipTest("build the offline .NET validator first")
        self.assertEqual(app.gate(self.doc), [])
        self.doc[app.MAIN] = self.doc[app.MAIN].replace(
            b"<w:body>", b"<w:body><w:invalid/>"
        )
        self.assertTrue(app.sdk(self.doc))

    def test_protect_fields(self):
        self.doc[app.MAIN] = self.doc[app.MAIN].replace(
            b"{{Body}}", b"{{Na</w:t><w:tab/><w:t>me}}"
        )
        with self.assertRaises(ValueError):
            app.fill(self.doc, {"Name": "test"}, {})
