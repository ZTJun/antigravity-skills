import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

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

    def test_formula_coverage_rejects_false_pass_and_wrong_sheet(self):
        doc = self.book()
        doc["xl/_rels/workbook.xml.rels"] = link(
            "worksheet", "/xl/worksheets/sheet2.xml"
        )
        for names, count in [([], 0), (["Other"], 1), (["Data"], 0)]:
            scan = {"sheets_checked": names, "formula_count": count, "errors": []}
            result = review.workbook(doc, formula_scan=scan)
            self.assertIn("FORMULA_COVERAGE", [e["rule"] for e in result["errors"]])
            self.assertNotIn("Other", str(result))
            self.assertNotIn("Data", str(result))
        scan["formula_count"] = 1
        self.assertFalse(review.workbook(doc, formula_scan=scan)["errors"])

    def test_real_formula_scan_counts_shared_primary_and_empty_sheet(self):
        doc = self.book()
        name = "xl/worksheets/sheet2.xml"
        for cells, total, counted in [
            (
                '<c r="A1"><f t="shared" si="0" ref="A1:A2">B1</f></c><c r="A2"><f t="shared" si="0"/></c>',
                2,
                1,
            ),
            ("", 0, 0),
        ]:
            doc[name] = (
                f'<worksheet xmlns="{review.S}"><sheetData><row>{cells}</row></sheetData></worksheet>'.encode()
            )
            result = review.workbook(doc, formula_scan=office.formula_scan(doc))
            self.assertEqual(result["formulas"], total)
            self.assertEqual(result["formula_scan"]["formulas"], counted)
            self.assertFalse(result["errors"])
        doc[review.WORKBOOK] = (
            f'<workbook xmlns="{review.S}"><sheets/></workbook>'.encode()
        )
        with self.assertRaisesRegex(ValueError, "NO_SHEETS"):
            review.workbook(doc)

    def test_formula_scan_failure_and_redaction(self):
        for data in [
            b"private error",
            b"{}",
            b'{"sheets_checked":"Data","formula_count":0,"errors":[],"error_count":0}',
        ]:
            with (
                patch.object(
                    office.subprocess,
                    "run",
                    return_value=subprocess.CompletedProcess([], 0, data),
                ),
                self.assertRaisesRegex(ValueError, "^FORMULA_SCAN_FAILED$"),
            ):
                office.formula_scan(self.book())
        scan = {
            "sheets_checked": ["Data"],
            "formula_count": 1,
            "errors": [{"type": "unknown_name_ref", "formula": "PrivateName"}],
        }
        result = review.workbook(self.book(), formula_scan=scan)
        self.assertFalse(result["errors"])
        self.assertNotIn("PrivateName", str(result))
        self.assertIn("FORMULA_REVIEW", [w["rule"] for w in result["warnings"]])
        scan["errors"][0]["type"] = "error_value"
        self.assertIn(
            "FORMULA_ERROR",
            [
                e["rule"]
                for e in review.workbook(self.book(), formula_scan=scan)["errors"]
            ],
        )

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
        self.assertFalse(
            review.workbook(doc, formula_scan=office.formula_scan(doc))["errors"]
        )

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
                trial = subprocess.run(
                    [
                        sys.executable,
                        "-B",
                        office.__file__,
                        "check",
                        path,
                        "--formula-check",
                    ],
                    check=False,
                    capture_output=True,
                )
                checked = json.loads(trial.stdout)
                scanned = checked["formula_scan"]
                self.assertNotIn(str(path), str(checked))
                self.assertEqual(trial.returncode, int(bool(checked["errors"])))
                if scanned["worksheets"] < scanned["expected_worksheets"]:
                    self.assertIn(
                        "FORMULA_COVERAGE", [e["rule"] for e in checked["errors"]]
                    )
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
