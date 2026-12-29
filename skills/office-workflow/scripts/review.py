"""Read-only evidence for human review. Never render, compute or echo content."""

import posixpath
import re
from urllib.parse import unquote

from editorial import prose, repeated_shapes
from parts import ET, TOKEN, R, xml

PRESENTATION = "ppt/presentation.xml"
WORKBOOK = "xl/workbook.xml"
P = "http://schemas.openxmlformats.org/presentationml/2006/main"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
S = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
XDR = "http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing"
C = "http://schemas.openxmlformats.org/drawingml/2006/chart"
NS = {"p": P, "a": A, "s": S, "xdr": XDR, "c": C}


def placeholders(doc):
    found = set()
    for name, data in doc.items():
        if not name.endswith(".xml"):
            continue
        root = xml(data)
        for node in root.iter(f"{{{A}}}p", f"{{{S}}}si", f"{{{S}}}is"):
            found.update(TOKEN.findall("".join(node.itertext())))
        for node in root.iter(ET.Element):
            if (
                node.tag not in (f"{{{S}}}f", f"{{{C}}}f")
                and node.text
                and "{{" in node.text
            ):
                found.update(TOKEN.findall(node.text))
    return found


def target(doc, source, ref, *kinds, attr="id"):
    folder, name = posixpath.split(source)
    rels = xml(doc[f"{folder}/_rels/{name}.rels"])
    key = ref.get(f"{{{R}}}{attr}")
    matches = [
        r
        for r in rels
        if r.get("Id") == key
        and r.get("Type") in {R + "/" + kind for kind in kinds}
        and r.get("TargetMode") != "External"
    ]
    if not key or len(matches) != 1:
        raise ValueError("REL_TYPE_OR_ID")
    path = posixpath.normpath(
        posixpath.join(folder, unquote(matches[0].get("Target")))
    ).lstrip("/")
    if path not in doc:
        raise ValueError("REL_MISSING")
    return path


def slides(doc):
    warnings = []
    errors = []
    smartart = 0
    ids = xml(doc[PRESENTATION]).findall("p:sldIdLst/p:sldId", NS)
    if not ids:
        raise ValueError("NO_SLIDES")
    for number, ref in enumerate(ids, 1):
        part = target(doc, PRESENTATION, ref, "slide")
        slide = xml(doc[part])
        loc = {"slide": number, "part": part}
        for diagram in slide.iter(
            "{http://schemas.openxmlformats.org/drawingml/2006/diagram}relIds"
        ):
            smartart += 1
            for attr, kind in [
                ("dm", "diagramData"),
                ("lo", "diagramLayout"),
                ("qs", "diagramQuickStyle"),
                ("cs", "diagramColors"),
            ]:
                try:
                    target(doc, part, diagram, kind, attr=attr)
                except (KeyError, ValueError):
                    errors.append({**loc, "rule": "SMARTART_REL", "relation": kind})
        if (
            slide.find(".//p:pic", NS) is not None
            and slide.find(".//a:t", NS) is None
            and slide.find(".//p:graphicFrame", NS) is None
        ):
            warnings.append(
                {
                    **loc,
                    "rule": "PICTURE_ONLY",
                    "reason": "本页含图片但未找到文字或图表框；核对是否整页栅格化",
                }
            )
        blocks = []
        for index, shape in enumerate(slide.findall(".//p:sp", NS), 1):
            text = "".join(t.text or "" for t in shape.findall(".//a:t", NS)).strip()
            placeholder = shape.find("p:nvSpPr/p:nvPr/p:ph", NS)
            role = placeholder.get("type") if placeholder is not None else None
            if role not in ("sldNum", "dt", "ftr", "hdr"):
                paragraphs = [
                    "".join(t.text or "" for t in p.findall(".//a:t", NS))
                    for p in shape.findall("p:txBody/a:p", NS)
                ]
                visible = "\n".join(paragraphs).strip()
                blocks.append((index, role, " ".join(visible.split()).rstrip("。")))
                warnings.extend(prose(visible, **loc, shape=index))
            if re.fullmatch(r"\d{1,3}\s*[|｜/]\s*[A-Z][A-Z &-]{1,35}", text):
                warnings.append(
                    {
                        **loc,
                        "shape": index,
                        "rule": "LABEL",
                        "reason": "检查编号加英文标签是否有导航用途",
                    }
                )
            fit = shape.find(".//a:normAutofit", NS)
            if fit is not None and fit.get("fontScale", "100000") not in (
                "100000",
                "100%",
            ):
                warnings.append(
                    {
                        **loc,
                        "shape": index,
                        "rule": "SHRINK",
                        "reason": "文本框设置了字号缩放，核对投影可读性与同级标题",
                    }
                )
        warnings.extend(repeated_shapes(blocks, **loc))
    return {
        "slides": len(ids),
        "smartart": smartart,
        "warnings": warnings,
        "errors": errors,
    }


# Only ordinary A1 row/column ranges can be compared statically. Named ranges,
# tables and spill expressions require Excel. Never treat their caches as proof.
AREA = re.compile(
    r"(?:'((?:[^']|'')+)'|([^'!\[\]]+))!\$?([A-Z]{1,3})\$?([1-9]\d*)(?::\$?([A-Z]{1,3})\$?([1-9]\d*))?",
    re.IGNORECASE,
)


def series_size(formula, names, loc, errors, warnings):
    if not formula:
        warnings.append(
            {
                **loc,
                "rule": "STATIC_SERIES",
                "reason": "未找到单元格引用，核对系列是否随源数据更新",
            }
        )
        return None
    if "#REF!" in formula.upper():
        errors.append({**loc, "rule": "CHART_REF"})
        return None
    m = AREA.fullmatch(formula)
    if not m:
        warnings.append(
            {**loc, "rule": "VERIFY_RANGE", "reason": "复杂数据源须在 Excel 中检查"}
        )
        return None
    if (m[1] or m[2]).replace("''", "'").casefold() not in names:
        errors.append({**loc, "rule": "CHART_SHEET"})
        return None

    def column(text):
        value = 0
        for char in text.upper():
            value = value * 26 + ord(char) - 64
        return value

    left, right = column(m[3]), column(m[5] or m[3])
    top, bottom = int(m[4]), int(m[6] or m[4])
    if max(left, right) > 16384 or max(top, bottom) > 1048576:
        errors.append({**loc, "rule": "CHART_RANGE"})
        return None
    if left != right and top != bottom:
        warnings.append(
            {
                **loc,
                "rule": "VERIFY_RANGE",
                "reason": "二维区域需核对多级分类与数据方向",
            }
        )
        return None
    return abs(right - left) + abs(top - bottom) + 1


def check_formula(text, names, loc, errors, warnings):
    # Skip Excel string literals, then inspect sheet qualifiers, not function names.
    expr = re.sub(r'"(?:[^"]|"")*"', "", text)
    if "#REF!" in expr.upper():
        errors.append({**loc, "rule": "FORMULA_REF"})
        return
    if "!" not in expr:
        return
    if "[" in expr or re.search(r"[^!(),]+:[^!(),]+!", expr):
        warnings.append(
            {**loc, "rule": "VERIFY_FORMULA", "reason": "核对结构化、外部或三维引用"}
        )
        return
    for m in re.finditer(r"(?:'((?:[^']|'')+)'|([\w.]+))!", expr):
        if (m[1] or m[2]).replace("''", "'").casefold() not in names:
            errors.append({**loc, "rule": "FORMULA_SHEET"})
            return


def workbook(doc, *, formula_scan=None):
    errors, warnings, charts = [], [], []
    formulas = 0
    worksheets = []
    expressions = 0
    sheets = xml(doc[WORKBOOK]).findall("s:sheets/s:sheet", NS)
    names = {s.get("name").casefold() for s in sheets}
    if not names:
        raise ValueError("NO_SHEETS")
    for index, ref in enumerate(sheets, 1):
        part = target(doc, WORKBOOK, ref, "worksheet", "chartsheet")
        sheet = xml(doc[part])
        if sheet.tag == f"{{{S}}}worksheet":
            worksheets.append(ref.get("name"))
        for cell in sheet.findall("s:sheetData/s:row/s:c", NS):
            f = cell.find("s:f", NS)
            loc = {"sheet": index, "cell": cell.get("r"), "part": part}
            if f is not None:
                formulas += 1
                # The secondary checker counts expressions, not shared followers.
                if f.text:
                    expressions += 1
                check_formula(f.text or "", names, loc, errors, warnings)
                if not cell.findtext("s:v", namespaces=NS):
                    warnings.append(
                        {
                            **loc,
                            "rule": "NO_CACHE",
                            "reason": "缺少缓存值；需在 Excel 重算核对",
                        }
                    )
            if cell.get("t") == "e":
                errors.append({**loc, "rule": "CELL_ERROR"})
        for drawing in sheet.findall("s:drawing", NS):
            path = target(doc, part, drawing, "drawing")
            for i, anchor in enumerate(xml(doc[path]), 1):
                for link in anchor.findall(".//c:chart", NS):
                    chart = target(doc, path, link, "chart")
                    loc = {"sheet": index, "anchor": i, "part": chart}
                    if anchor.tag not in {
                        f"{{{XDR}}}{k}Anchor"
                        for k in ("oneCell", "twoCell", "absolute")
                    }:
                        errors.append({**loc, "rule": "CHART_ANCHOR"})
                    plot = xml(doc[chart]).find("c:chart/c:plotArea", NS)
                    groups = [g for g in plot if g.findall("c:ser", NS)]
                    if not groups:
                        errors.append({**loc, "rule": "NO_SERIES"})
                    for group in groups:
                        kind = ET.QName(group).localname
                        charts.append({**loc, "type": kind})
                        if kind not in ("barChart", "pieChart"):
                            warnings.append(
                                {
                                    **loc,
                                    "rule": "VERIFY_SERIES",
                                    "reason": "此类图表须另查数据绑定",
                                }
                            )
                            continue
                        for j, series in enumerate(group.findall("c:ser", NS), 1):
                            pos = {**loc, "series": j}
                            sizes = [
                                series_size(
                                    series.findtext(f"c:{key}/*/c:f", namespaces=NS),
                                    names,
                                    {**pos, "role": key},
                                    errors,
                                    warnings,
                                )
                                for key in ("cat", "val")
                            ]
                            if None not in sizes and sizes[0] != sizes[1]:
                                errors.append({**pos, "rule": "SERIES_LENGTH"})
    report = {
        "sheets": len(sheets),
        "formulas": formulas,
        "charts": charts,
        "warnings": warnings,
        "errors": errors,
    }
    if formula_scan is not None:
        checked = formula_scan["sheets_checked"]
        count = formula_scan["formula_count"]
        report["formula_scan"] = {
            "worksheets": len(checked),
            "expected_worksheets": len(worksheets),
            "formulas": count,
            "expected_formulas": expressions,
        }
        if sorted(checked) != sorted(worksheets) or count != expressions:
            errors.append(
                {
                    "rule": "FORMULA_COVERAGE",
                    "reason": "工作表或公式扫描范围不符，须补查",
                }
            )
        for issue in formula_scan["errors"]:
            if issue["type"] in ("unknown_name_ref", "broken_sheet_ref"):
                # MiniMax's regex also matches quoted literals and case variants.
                # Actual missing sheets are independently checked by check_formula.
                warnings.append({"rule": "FORMULA_REVIEW"})
            else:
                errors.append({"rule": "FORMULA_ERROR"})
    return report
