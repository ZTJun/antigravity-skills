import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import office
import review
from parts import CORE, MAIN, REL, R, blank, fill, package


def document(text):
    doc = blank({"font": "SimSun", "western": "Times New Roman", "size": 12})
    fill(doc, {"Body": text}, {})
    return doc


def shape(role, text):
    return f'<p:sp><p:nvSpPr><p:nvPr><p:ph type="{role}"/></p:nvPr></p:nvSpPr><p:txBody><a:p><a:r><a:t>{text}</a:t></a:r></a:p></p:txBody></p:sp>'


def deck(content):
    return {
        review.PRESENTATION: f'<p:presentation xmlns:p="{review.P}" xmlns:r="{R}"><p:sldIdLst><p:sldId r:id="s"/></p:sldIdLst></p:presentation>'.encode(),
        "ppt/_rels/presentation.xml.rels": f'<Relationships xmlns="{REL}"><Relationship Id="s" Type="{R}/slide" Target="slides/slide3.xml"/></Relationships>'.encode(),
        "ppt/slides/slide3.xml": f'<p:sld xmlns:p="{review.P}" xmlns:a="{review.A}" xmlns:r="{R}">{content}</p:sld>'.encode(),
    }


class Editorial(unittest.TestCase):
    def test_subtitle_before_title_split_across_runs(self):
        doc = deck(
            shape("subTitle", "试点</a:t></a:r><a:r><a:t>结果。")
            + shape("title", "试点结果")
        )
        hits = review.slides(doc)["warnings"]
        self.assertEqual(
            [(h["rule"], h["slide"], h["shape"]) for h in hits],
            [("REDUNDANT_SUBTITLE", 1, 1)],
        )
        self.assertNotIn("试点", str(hits))
        self.assertFalse(hits[0]["autofix"])
        doc = deck(
            shape("title", "完成率变了吗？") + shape("subTitle", "两批样本各有20人")
        )
        self.assertFalse(review.slides(doc)["warnings"])

    def test_duplicate_shapes_are_candidates(self):
        result = review.slides(deck(shape("body", "第二批完成率为75%") * 2))
        self.assertEqual(result["warnings"][0]["rule"], "DUPLICATE_MESSAGE")
        self.assertEqual(result["warnings"][0]["shape"], 2)
        self.assertFalse(review.slides(deck(shape("body", "12") * 2))["warnings"])

    def test_duplicate_subtitle_and_body_are_order_independent(self):
        subtitle = shape("subTitle", "比较两批的完成率")
        body = shape("body", "比较两批的完成率")
        for contents in (subtitle + body, body + subtitle):
            self.assertEqual(
                [i["rule"] for i in review.slides(deck(contents))["warnings"]],
                ["DUPLICATE_MESSAGE"],
            )

    def test_code_and_references_do_not_create_editorial_warnings(self):
        text = "`src/demo.py`，参考文献（2022）（2023），参见「实验（第一批）（第二批）」和『src/demo.py』。"
        self.assertFalse(review.slides(deck(shape("body", text)))["warnings"])

    def test_notes_and_paths_no_autofix_or_text(self):
        doc = document("样本（清洗后）来自两批（筛选前），见src/private_demo.py。")
        original = doc.copy()
        hits = office.lint(doc)
        self.assertEqual(doc, original)
        self.assertEqual(
            {h["rule"] for h in hits}, {"PARENTHETICAL_OVERUSE", "PROCESS_LEAKAGE"}
        )
        self.assertFalse(any(h["autofix"] for h in hits))
        self.assertNotIn("private_demo", str(hits))
        self.assertNotIn("筛选", str(hits))
        self.assertTrue(all(h["location"]["paragraph"] == 1 for h in hits))
        self.assertFalse(
            office.lint(
                document("详见https://example.org/src/test.py 或“见src/test.py”。")
            )
        )
        doc[MAIN] = doc[MAIN].replace(
            b"<w:p>", b'<w:p><w:pPr><w:pStyle w:val="Code"/></w:pPr>'
        )
        self.assertFalse(office.lint(doc))

    def test_specific_limits_do_not_trigger_generic_warning(self):
        self.assertFalse(
            office.lint(document("数据来自离散制造产线，尚未覆盖连续生产场景。"))
        )
        doc = deck(shape("body", "需要指出的是，实际效果仍需结合实际情况综合判断。"))
        self.assertIn(
            "DEFENSIVE_PROSE", [h["rule"] for h in review.slides(doc)["warnings"]]
        )

    def test_smartart_relationships(self):
        frame = '<p:graphicFrame><a:graphic><a:graphicData><dgm:relIds xmlns:dgm="http://schemas.openxmlformats.org/drawingml/2006/diagram" r:dm="data" r:lo="layout" r:qs="style" r:cs="color"/></a:graphicData></a:graphic></p:graphicFrame>'
        doc = deck(frame)
        self.assertEqual(review.slides(doc)["errors"][0]["rule"], "SMARTART_REL")
        rels = []
        for key, kind in [
            ("data", "diagramData"),
            ("layout", "diagramLayout"),
            ("style", "diagramQuickStyle"),
            ("color", "diagramColors"),
        ]:
            rels.append(
                f'<Relationship Id="{key}" Target="../diagrams/{key}.xml" Type="{R}/{kind}"/>'
            )
            doc["ppt/diagrams/" + key + ".xml"] = b"<stub/>"
        doc["ppt/slides/_rels/slide3.xml.rels"] = (
            f'<Relationships xmlns="{REL}">{"".join(rels)}</Relationships>'.encode()
        )
        result = review.slides(doc)
        self.assertEqual(result["smartart"], 1)
        self.assertFalse(result["errors"])


class Metadata(unittest.TestCase):
    def test_compare_cli_hides_private_names_values_and_targets(self):
        doc = document("正文")
        changed = doc.copy()
        changed[CORE] = changed[CORE].replace(b"{{Name}}", b"private-author")
        changed["docProps/app.xml"] = (
            b'<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"><Application>private-tool</Application><Company>private-company</Company></Properties>'
        )
        changed["docProps/custom.xml"] = (
            b'<Properties><property name="private-key">private-data</property></Properties>'
        )
        changed["_rels/.rels"] = changed["_rels/.rels"].replace(
            b"</Relationships>",
            b'<Relationship Id="a" TargetMode="External" Target="https://private-example.org" Type="link"/></Relationships>',
        )
        with tempfile.TemporaryDirectory() as tmp:
            before = Path(tmp) / "before.docx"
            after = Path(tmp) / "after.docx"
            before.write_bytes(package(doc))
            original = package(changed)
            after.write_bytes(original)
            r = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    office.__file__,
                    "metadata",
                    after,
                    "--before",
                    before,
                ],
                capture_output=True,
                check=True,
            )
            self.assertFalse(r.stderr)
            self.assertNotIn(b"private-", r.stdout)
            fields = json.loads(r.stdout)["fields"]
            self.assertEqual(fields["creator"], "changed")
            for key in (
                "Company",
                "Application",
                "customProperties",
                "externalRelationships",
            ):
                self.assertEqual(fields[key], "added")
            self.assertEqual(after.read_bytes(), original)

    def test_replaced_link_same_count_and_nested_metadata(self):
        original = document("报告")
        edited = original.copy()
        edited[CORE] = original[CORE].replace(b"{{Name}}", b"example")
        a = {
            "ppt/embeddings/data.xlsx": package(original),
            "_rels/.rels": b'<Relationships><Relationship TargetMode="External" Target="a"/></Relationships>',
        }
        b = {
            "ppt/embeddings/data.xlsx": package(edited),
            "_rels/.rels": a["_rels/.rels"].replace(b'"a"', b'"b"'),
        }
        fields = office.metadata(b, a)["fields"]
        self.assertEqual(
            fields, {"embedded.creator": "changed", "externalRelationships": "changed"}
        )
        self.assertFalse(office.metadata(a, a)["fields"])

    def test_unknown_fields_and_paths_never_echo(self):
        doc = document("报告")
        doc["docProps/app.xml"] = b"<Properties><private>secret</private></Properties>"
        result = office.metadata(doc)
        self.assertNotIn("private", str(result))
        self.assertNotIn("secret", str(result))
        self.assertIn("otherProperties", result["fields"])
