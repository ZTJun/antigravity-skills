import copy
import hashlib
import json
import os
import posixpath
import re
import shutil
import subprocess
from functools import lru_cache
from pathlib import Path
from urllib.parse import unquote

from editorial import prose
from parts import CORE, CT, ET, MAIN, TYPE, M, W, dump, package, set_text, stories, xml

HERE = Path(__file__).resolve().parent
CACHE = Path.home() / ".cache/office-workflow"
DLL = CACHE / "build/bin/Validator/debug/Validator.dll"
ROOT = Path(
    os.getenv(
        "OFFICE_SCHEMAS",
        HERE.parents[2] / "archived/skills/docx/scripts/office/schemas",
    )
)
ISO = ROOT / "ISO-IEC29500-4_2016"
OPC = ROOT / "ecma/fouth-edition"
MC = "{http://schemas.openxmlformats.org/markup-compatibility/2006}"
DC_HASH = {
    "dc.xsd": "bc1d454db1bb20dfb1867a3fe0cf007775fc4afa33a5df425c12d854f049f1f6",
    "dcterms.xsd": "6328c8b574c166f8ebc28d07231e6ee47121e9791689b70c3afa665f22099fed",
    "dcmitype.xsd": "4980845d0bedcf45e707fa64eb47492ae4f95ac4ae42f5c3c68b58c0bc9e8e49",
}


def dotnet():
    candidates = [os.environ.get("DOTNET_ROOT", "") + "/dotnet", shutil.which("dotnet")]
    candidates += [
        f"{root}/opt/dotnet@10/libexec/dotnet"
        for root in ("/opt/homebrew", "/usr/local")
    ]
    for path in candidates:
        if not path or path == "/dotnet" or not os.access(path, os.X_OK):
            continue
        if re.search(
            rb"^10\.",
            subprocess.check_output([path, "--list-sdks"], timeout=10),
            re.MULTILINE,
        ):
            return path
    return None


def sdk(doc, fmt="docx"):
    exe = dotnet()
    if (
        not exe
        or not DLL.is_file()
        or any(
            p.stat().st_mtime > DLL.stat().st_mtime
            for p in (HERE / "Validator").glob("*.*")
        )
    ):
        raise ValueError("BUILD_VALIDATOR")
    proc = subprocess.run(
        [exe, DLL, fmt],
        input=package(doc),
        capture_output=True,
        timeout=60,
        check=False,
    )
    if proc.returncode:
        raise ValueError("SDK_OPEN")
    return json.loads(proc.stdout)


class LocalSchemas(ET.Resolver):
    def resolve(self, url, public_id, context):
        filename = url.rsplit("/", 1)[-1]
        if filename in DC_HASH:
            path = CACHE / "dc-20030402" / filename
            if hashlib.sha256(path.read_bytes()).hexdigest() != DC_HASH[filename]:
                raise ValueError("SCHEMA_DIGEST")
            return self.resolve_filename(str(path), context)
        if filename == "xml.xsd":
            return self.resolve_filename(str(ISO / filename), context)
        if not Path(url).resolve().is_relative_to(ROOT.resolve()):
            raise ValueError("EXTERNAL_SCHEMA")


@lru_cache(None)
def schema(path):
    parser = ET.XMLParser(resolve_entities=False, no_network=True)
    parser.resolvers.add(LocalSchemas())
    return ET.XMLSchema(ET.parse(str(path), parser))


def schema_path(n, fmt="docx", namespace=None):
    if n == CT:
        return OPC / "opc-contentTypes.xsd"
    if n.endswith(".rels"):
        return OPC / "opc-relationships.xsd"
    if n == CORE:
        return OPC / "opc-coreProperties.xsd"
    if fmt in ("pptx", "xlsx"):
        prefix = "ppt/" if fmt == "pptx" else "xl/"
        if n.startswith(prefix):
            name = {
                "http://schemas.openxmlformats.org/drawingml/2006/chart": "dml-chart",
                "http://schemas.openxmlformats.org/drawingml/2006/main": "dml-main",
                "http://schemas.openxmlformats.org/drawingml/2006/diagram": "dml-diagram",
                "http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing": "dml-spreadsheetDrawing",
                "http://schemas.openxmlformats.org/presentationml/2006/main": "pml",
                "http://schemas.openxmlformats.org/spreadsheetml/2006/main": "sml",
            }.get(namespace)
            return ISO / (name + ".xsd") if name else None
    for part, filename in [
        ("docProps/app.xml", "shared-documentPropertiesExtended"),
        ("docProps/custom.xml", "shared-documentPropertiesCustom"),
        ("customXml/itemProps", "shared-customXmlDataProperties"),
        ("word/theme/", "dml-main"),
        ("word/charts/", "dml-chart"),
        ("word/diagrams/", "dml-diagram"),
    ]:
        if n.startswith(part):
            return ISO / (filename + ".xsd")
    if re.fullmatch(
        r"word/(document|styles|settings|fontTable|webSettings|numbering|header\d*|footer\d*|footnotes|endnotes|comments)\.xml",
        n,
    ):
        return ISO / "wml.xsd"


def baseline(root):
    # Check the Transitional view. The SDK independently sees the original bytes.
    d = copy.deepcopy(root)
    ignore = {d.nsmap.get(prefix) for prefix in d.get(MC + "Ignorable", "").split()}
    ignore.discard(None)
    ignore.discard(W[1:-1])
    for alt in list(d.iter(MC + "AlternateContent")):
        fallback = alt.find(MC + "Fallback")
        if fallback is None:
            raise ValueError("MISSING_MC_FALLBACK")
        parent = alt.getparent()
        for ch in list(fallback):
            parent.insert(parent.index(alt), ch)
        parent.remove(alt)
    for node in list(d.iter(ET.Element)):
        if ET.QName(node).namespace in ignore and node is not d:
            node.getparent().remove(node)
            continue
        for key in list(node.attrib):
            if ET.QName(key).namespace in ignore or key.startswith(MC):
                del node.attrib[key]
    return d


FORMATS = {
    "docx": (MAIN, (TYPE + "document.main+xml", TYPE + "template.main+xml")),
    "pptx": (
        "ppt/presentation.xml",
        (
            "application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml",
        ),
    ),
    "xlsx": (
        "xl/workbook.xml",
        ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml",),
    ),
}


def structure(doc, fmt="docx"):
    issues = []
    main, types = FORMATS[fmt]
    for n in (CT, main, "_rels/.rels"):
        if n not in doc:
            issues.append({"rule": "MISSING_PART", "part": n})
    for n, data in doc.items():
        if (
            fmt != "docx"
            and not n.endswith((".xml", ".rels"))
            and not n.startswith(
                (
                    "ppt/media/",
                    "xl/media/",
                    "docProps/thumbnail.",
                    "ppt/fonts/",
                    "xl/fonts/",
                )
            )
            and not re.fullmatch(r"xl/printerSettings/printerSettings\d+\.bin", n)
            and not (fmt == "pptx" and re.fullmatch(r"ppt/embeddings/[^/]+\.xlsx", n))
        ):
            issues.append({"rule": "UNVERIFIED_PART", "part": n})
        if not n.endswith((".xml", ".rels")):
            continue
        d = xml(data)
        if n == CT:
            # SDK writers may use the main type as the default for .xml.
            overrides = [
                a.get("ContentType") for a in d if a.get("PartName") == "/" + main
            ]
            defaults = [
                a.get("ContentType")
                for a in d
                if a.get("Extension", "").lower() == "xml"
            ]
            effective = overrides or defaults
            if len(effective) != 1 or effective[0] not in types:
                issues.append({"rule": "MAIN_TYPE"})
        if n.endswith(".rels"):
            base = posixpath.dirname(posixpath.dirname(n))
            for rel in d:
                if rel.get("TargetMode") == "External":
                    if not rel.get("Type", "").endswith("/hyperlink"):
                        issues.append({"rule": "EXTERNAL_SOURCE", "part": n})
                    continue
                target = unquote(rel.get("Target", "").split("#")[0])
                if (
                    posixpath.normpath(posixpath.join(base, target)).lstrip("/")
                    not in doc
                ):
                    issues.append({"rule": "REL", "part": n})
        path = schema_path(n, fmt, ET.QName(d).namespace)
        if path:
            validator = schema(path)
            if not validator.validate(baseline(d)):
                issues.extend(
                    {"rule": "XSD", "part": n, "path": e.path, "id": e.type_name}
                    for e in validator.error_log[:20]
                )
        elif not re.fullmatch(r"customXml/item\d+.xml", n):
            issues.append({"rule": "NO_SCHEMA", "part": n})
    return issues


CJK = re.compile(r"[\u3400-\u9fff\u3040-\u30ff\uac00-\ud7af\uf900-\ufaff]")
EXEMPT = re.compile(
    r"code|sourcecode|verbatim|bibliography|reference|toc|quote|代码|参考文献|引文",
    re.IGNORECASE,
)


REASONS = {
    "QUOTE": "直引号紧邻中日韩文字，请检查引号方向",
    "QUOTE_PAIR": "段内引号未配对或方向不一致，请核对跨段引文",
    "SPACE_SPECIAL": "检查特殊空白或不可见字符",
    "SPACE_REPEAT": "连续空格需核对",
    "CJK_LATIN": "中西文边界存在手动空格",
    "CJK_MATH": "行内公式与中日韩文字之间缺少空格",
}


def quote_ranges(text, guarded):
    pairs = {"“": "”", "‘": "’", "「": "」", "『": "』"}
    stack = []
    bad = set()
    for i, c in enumerate(text):
        if any(a <= i < b for a, b in guarded):
            continue
        if c in pairs:
            stack.append((i, pairs[c]))
        elif c in pairs.values():
            if (
                c == "’"
                and i
                and text[i - 1].isascii()
                and text[i - 1].isalnum()
                and (not stack or stack[-1][1] != c)
            ):
                continue
            if stack and stack[-1][1] == c:
                start, _ = stack.pop()
                guarded.append((start, i + 1))
            else:
                bad.add(i)
    return bad.union(i for i, _ in stack)


def lint(doc, fix=False):
    hits = []
    styles = (
        {
            s.get(W + "styleId"): s.find(W + "name").get(W + "val", "")
            for s in xml(doc["word/styles.xml"]).findall(W + "style")
            if s.find(W + "name") is not None
        }
        if "word/styles.xml" in doc
        else {}
    )
    for name, root in stories(doc):
        depth = 0
        for pi, p in enumerate(root.iter(W + "p"), 1):

            def protected(node):
                key = node.get(W + "val", "")
                return EXEMPT.search(key + " " + styles.get(key, ""))

            skip = any(protected(st) for st in p.iter(W + "pStyle"))
            chars, loc = [], []
            run = 0
            for node in p.iter():
                if node is p or next(node.iterancestors(W + "p"), None) is not p:
                    continue
                if node.tag == W + "r":
                    run += 1
                if node.tag == W + "fldChar":
                    depth = max(
                        0,
                        depth
                        + {"begin": 1, "end": -1}.get(node.get(W + "fldCharType"), 0),
                    )
                if node.tag == M + "oMath":
                    chars.append("\ufffc")
                    loc.append((node, run, 0))
                elif (
                    node.tag == W + "t"
                    and not depth
                    and not skip
                    and not any(
                        a.tag in {W + "hyperlink", W + "fldSimple", W + "del"}
                        for a in node.iterancestors()
                    )
                    and not any(
                        protected(st) for st in node.getparent().iter(W + "rStyle")
                    )
                ):
                    for offset, c in enumerate(node.text or ""):
                        chars.append(c)
                        loc.append((node, run, offset))
                elif node.tag in {
                    W + "t",
                    W + "br",
                    W + "tab",
                    W + "fldChar",
                    W + "drawing",
                }:
                    chars.append("\n")
                    loc.append((node, run, 0))
            text = "".join(chars)
            if re.match(
                r"^\s*(?:print\(|def |import |from \w+ import |console\.log\(|\$ |>>> )",
                text,
            ):
                continue
            guarded = [
                m.span()
                for m in re.finditer(
                    r"`[^`]*`|(?:https?://|[A-Za-z]:\\|/)[^\s“”‘’「」『』，。；]+|\{\{[^}]+\}\}",
                    text,
                )
            ]
            bad_quotes = quote_ranges(text, guarded)
            if (
                not fix
                and name == MAIN
                and not skip
                and next(p.iterancestors(W + "tbl"), None) is None
            ):
                hits.extend(
                    prose(text, format="docx", location={"part": name, "paragraph": pi})
                )
            changes = []
            for i, c in enumerate(text):
                if i not in bad_quotes and any(a <= i < b for a, b in guarded):
                    continue
                l, r = text[i - 1] if i else "", text[i + 1 : i + 2]
                rule = None
                if i in bad_quotes:
                    rule = "QUOTE_PAIR"
                elif c in '"＂' and (CJK.match(l) or CJK.match(r)):
                    rule = "QUOTE"
                elif c in "\u00a0\u200b\u200c\u200d\u2060\ufeff\u3000\u202f":
                    rule = "SPACE_SPECIAL"
                elif c == " " and l == " ":
                    rule = "SPACE_REPEAT"
                elif (
                    c == " "
                    and (
                        (CJK.match(l) and re.match("[a-zA-Z]", r))
                        or (CJK.match(r) and re.match("[a-zA-Z]", l))
                    )
                    and not any(i == end or i + 1 == start for start, end in guarded)
                ):
                    rule = "CJK_LATIN"
                elif c == "\ufffc" and (CJK.match(l) or CJK.match(r)):
                    rule = "CJK_MATH"
                if not rule:
                    continue
                node, ri, offset = loc[i]
                safe = (
                    rule == "CJK_LATIN"
                    and not guarded
                    and not bad_quotes
                    and not depth
                    and not skip
                    and not any(
                        a.tag in {W + "sdt", W + "ins"} for a in node.iterancestors()
                    )
                    and not re.search(r'[=;{}<>"`\\]|\b(?:import|print|def)\b', text)
                )
                hits.append(
                    {
                        "rule": "TYPO_" + rule,
                        "severity": "warning",
                        "reason": REASONS[rule],
                        "format": "docx",
                        "location": {
                            "part": name,
                            "paragraph": pi,
                            "run": ri,
                            "offset": offset,
                        },
                        "codepoint": f"U+{ord(c):04X}"
                        if rule != "CJK_MATH"
                        else "OMML",
                        "autofix": safe,
                    }
                )
                if safe and fix:
                    changes.append((node, offset))
            for t, i in reversed(changes):
                set_text(t, t.text[:i] + t.text[i + 1 :])
        if fix:
            doc[name] = dump(root)
    return hits
