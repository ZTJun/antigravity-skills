import json
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import office
import review
from parts import MAIN, REL, R, dump, load, xml

ASSETS = Path(__file__).resolve().parents[2] / "OfficeCli"
BOOK = ASSETS / "assets/showcase/sales-dashboard.xlsx"
DECK = ASSETS / "skills/morph-ppt/reference/styles/bw--mono-line/bw__mono_line.pptx"


def link(kind, target):
    return f'<Relationships xmlns="{REL}"><Relationship Id="id" Type="{R}/{kind}" Target="{target}"/></Relationships>'.encode()


class Review(unittest.TestCase):
    def test_slides_in_show_order(self):
        doc = {
            review.PRESENTATION: f'<p:presentation xmlns:p="{review.P}" xmlns:r="{R}"><p:sldIdLst><p:sldId r:id="id"/></p:sldIdLst></p:presentation>'.encode(),
            "ppt/_rels/presentation.xml.rels": link("slide", "slides/slide7.xml"),
            "ppt/slides/slide7.xml": f'<p:sld xmlns:p="{review.P}" xmlns:a="{review.A}"><p:sp><a:p><a:r><a:t>01 | </a:t></a:r><a:r><a:t>OVERVIEW</a:t></a:r></a:p></p:sp></p:sld>'.encode(),
        }
        result = review.slides(doc)
        self.assertEqual(result["warnings"][0]["rule"], "LABEL")
        self.assertEqual(result["warnings"][0]["slide"], 1)
        self.assertNotIn("OVERVIEW", str(result))
        doc["ppt/slides/slide7.xml"] = (
            f'<p:sld xmlns:p="{review.P}"><p:pic/></p:sld>'.encode()
        )
        self.assertEqual(review.slides(doc)["warnings"][0]["rule"], "PICTURE_ONLY")
        doc["ppt/_rels/presentation.xml.rels"] = link("theme", "slides/slide7.xml")
        with self.assertRaisesRegex(ValueError, "REL"):
            review.slides(doc)

    def book(self):
        return {
            review.WORKBOOK: f'<workbook xmlns="{review.S}" xmlns:r="{R}"><sheets><sheet name="Data" r:id="id"/></sheets></workbook>'.encode(),
            "xl/_rels/workbook.xml.rels": link("worksheet", "worksheets/sheet2.xml"),
            "xl/worksheets/sheet2.xml": f'<worksheet xmlns="{review.S}" xmlns:r="{R}"><sheetData><row><c r="B4"><f>SUM(B2:B3)</f></c></row></sheetData><drawing r:id="id"/></worksheet>'.encode(),
            "xl/worksheets/_rels/sheet2.xml.rels": link(
                "drawing", "../drawings/drawing4.xml"
            ),
            "xl/drawings/drawing4.xml": f'<wsDr xmlns="{review.XDR}" xmlns:c="{review.C}" xmlns:r="{R}"><oneCellAnchor><graphicFrame><c:chart r:id="id"/></graphicFrame></oneCellAnchor></wsDr>'.encode(),
            "xl/drawings/_rels/drawing4.xml.rels": link("chart", "charts/chart9.xml"),
            "xl/drawings/charts/chart9.xml": f'<chartSpace xmlns="{review.C}"><chart><plotArea><pieChart><ser><cat><strRef><f>Data!$A$2:$A$3</f></strRef></cat><val><numRef><f>Data!$B$2:$B$3</f></numRef></val></ser></pieChart></plotArea></chart></chartSpace>'.encode(),
        }

    def test_floating_chart_and_empty_cache(self):
        doc = self.book()
        stats = review.workbook(doc)
        self.assertEqual(stats["formulas"], 1)
        self.assertEqual(stats["charts"][0]["type"], "pieChart")
        self.assertEqual(stats["errors"], [])
        self.assertEqual([w["rule"] for w in stats["warnings"]], ["NO_CACHE"])
        self.assertNotIn("Data!", str(stats))
        n = "xl/drawings/charts/chart9.xml"
        for replacement, rule in [
            (b"Data!$B$2:$B$4", "SERIES_LENGTH"),
            (b"Gone!$B$2:$B$3", "CHART_SHEET"),
            (b"#REF!", "CHART_REF"),
        ]:
            broken = {**doc, n: doc[n].replace(b"Data!$B$2:$B$3", replacement)}
            self.assertIn(rule, [e["rule"] for e in review.workbook(broken)["errors"]])

    def test_absolute_target_and_missing_formula_sheet(self):
        doc = self.book()
        doc["xl/_rels/workbook.xml.rels"] = link(
            "worksheet", "/xl/worksheets/sheet2.xml"
        )
        n = "xl/worksheets/sheet2.xml"
        doc[n] = doc[n].replace(b"SUM(B2:B3)", b"SUM('Missing data'!B2:B3)")
        stats = review.workbook(doc)
        self.assertEqual(stats["formulas"], 1)
        self.assertEqual(stats["errors"][0]["rule"], "FORMULA_SHEET")
        doc[n] = doc[n].replace(b"'Missing data'!", b"data!")
        self.assertFalse(review.workbook(doc)["errors"])

    def test_chart_sheet_and_hierarchical_categories(self):
        doc = self.book()
        doc["xl/_rels/workbook.xml.rels"] = link("chartsheet", "chartsheets/sheet2.xml")
        doc["xl/chartsheets/sheet2.xml"] = (
            f'<chartsheet xmlns="{review.S}" xmlns:r="{R}"><drawing r:id="id"/></chartsheet>'.encode()
        )
        doc["xl/chartsheets/_rels/sheet2.xml.rels"] = link(
            "drawing", "../drawings/drawing4.xml"
        )
        n = "xl/drawings/charts/chart9.xml"
        doc[n] = (
            doc[n]
            .replace(b"pieChart", b"barChart")
            .replace(b"strRef", b"multiLvlStrRef")
            .replace(b"$A$3", b"$B$3")
        )
        result = review.workbook(doc)
        self.assertFalse(result["errors"])
        self.assertEqual(result["warnings"][0]["rule"], "VERIFY_RANGE")

    def test_unknown_extension_has_no_schema(self):
        n = "xl/charts/style1.xml"
        errors = office.structure(
            {
                n: b'<chartStyle xmlns="http://schemas.microsoft.com/office/drawing/2012/chartStyle"/>'
            },
            "xlsx",
        )
        self.assertIn({"rule": "NO_SCHEMA", "part": n}, errors)

    def test_formula_error_is_located_and_redacted(self):
        doc = self.book()
        n = "xl/worksheets/sheet2.xml"
        doc[n] = doc[n].replace(b"SUM(B2:B3)", b"SUM(#REF!)")
        error = review.workbook(doc)["errors"][0]
        self.assertEqual(error["cell"], "B4")
        self.assertNotIn("SUM", str(error))
        doc[n] = doc[n].replace(b"SUM(#REF!)", b'IF(1,"#REF!",2)')
        self.assertFalse(review.workbook(doc)["errors"])

    def test_chart_data_is_checked_inside_presentation(self):
        n = "ppt/embeddings/Microsoft_Excel_Worksheet1.xlsx"
        book = self.book()
        sheet = "xl/worksheets/sheet2.xml"
        book[sheet] = book[sheet].replace(b"SUM(B2:B3)", b"SUM(#REF!)")
        result = {"warnings": [], "errors": []}
        office.check_embedded({n: office.package(book)}, result)
        self.assertTrue(result["errors"])
        self.assertEqual(result["errors"][0]["embedded"], n)
        self.assertIn("MISSING_PART", [x["rule"] for x in result["errors"]])

    def test_presentation_placeholders_do_not_scan_formulas(self):
        doc = self.book()
        doc["xl/worksheets/sheet2.xml"] = doc["xl/worksheets/sheet2.xml"].replace(
            b"SUM(B2:B3)", b"SUM({1,2})"
        )
        self.assertEqual(review.placeholders(doc), set())
        doc["ppt/slides/slide1.xml"] = (
            f'<a:p xmlns:a="{review.A}"><a:r><a:t>{{{{Na</a:t></a:r><a:r><a:t>me}}}}</a:t></a:r></a:p>'.encode()
        )
        self.assertEqual(review.placeholders(doc), {"Name"})

    @unittest.skipUnless(
        BOOK.exists() and DECK.exists() and office.DLL.exists(),
        "requires repository fixtures and SDK",
    )
    def test_real_packages_and_wrong_format(self):
        for path, fmt in [(BOOK, "xlsx"), (DECK, "pptx")]:
            doc = load(path)
            self.assertNotIn(MAIN, doc)
            self.assertTrue(office.structure(doc))
            self.assertFalse(office.gate(doc, fmt))
            result = subprocess.run(
                [sys.executable, "-B", office.__file__, "check", path],
                capture_output=True,
                check=True,
            )
            report = json.loads(result.stdout)
            self.assertEqual(report["status"], "formal_checks_only")
            if fmt == "xlsx":
                self.assertEqual(len(report["charts"]), 2)
                self.assertIn("STATIC_SERIES", [i["rule"] for i in report["warnings"]])
            else:
                self.assertEqual(report["slides"], 5)
            root = review.PRESENTATION if fmt == "pptx" else review.WORKBOOK
            tree = xml(doc[root])
            tree.set("unexpected", "bad")
            doc[root] = dump(tree)
            self.assertIn("XSD", [i["rule"] for i in office.structure(doc, fmt)])
            self.assertTrue(office.sdk(doc, fmt))
