"""DOCX workflow and read-only PPTX/XLSX checks. Never echo field values."""

import argparse
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import BadZipFile

import font_probe
import review
from checks import CACHE, DC_HASH, DLL, HERE, ISO, dotnet, lint, sdk, structure
from parts import (
    CORE,
    CT,
    ET,
    MAIN,
    META,
    TOKEN,
    TYPE,
    W,
    blank,
    fill,
    load,
    package,
    pending,
    stories,
    tag_of,
    xml,
)
from properties import metadata


def write(path, data):
    with os.fdopen(
        os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb"
    ) as out:
        out.write(data)


def digest(doc):
    h = hashlib.sha256()
    for n, data in sorted(doc.items()):
        h.update(n.encode() + b"\0" + hashlib.sha256(data).digest())
    return h.hexdigest()


def confirm(doc, receipt):
    if digest(doc) != receipt:
        raise ValueError("REVIEW_MISMATCH")


def doctor():
    return {
        "dotnet10": dotnet(),
        "validator": DLL.is_file(),
        "xsd": (ISO / "wml.xsd").is_file(),
        "dc": all((CACHE / "dc-20030402" / n).is_file() for n in DC_HASH),
        "osascript": shutil.which("osascript"),
        "permissions": "unverified until preview",
        "office": {
            n: Path("/Applications", f"Microsoft {n}.app").exists()
            for n in ("Word", "PowerPoint", "Excel")
        },
        "tex": {
            n: shutil.which(n)
            or (str(p) if (p := Path("/Library/TeX/texbin", n)).is_file() else None)
            for n in ("latexmk", "xelatex", "lualatex", "synctex")
        },
        "fonts": shutil.which("system_profiler") or shutil.which("fc-list"),
    }


def setup():
    exe = dotnet()
    if not exe:
        raise ValueError("NO_DOTNET_10")
    cache = CACHE / "dc-20030402"
    cache.mkdir(parents=True, exist_ok=True)
    for name, expected in DC_HASH.items():
        path = cache / name
        if not path.exists():
            data = subprocess.check_output(
                [
                    "curl",
                    "-fsS",
                    "--max-time",
                    "25",
                    "https://www.dublincore.org/schemas/xmls/qdc/2003/04/02/" + name,
                ],
                stderr=subprocess.DEVNULL,
            )
            if hashlib.sha256(data).hexdigest() != expected:
                raise ValueError("SCHEMA_DIGEST")
            write(path, data)
    subprocess.run(
        [
            exe,
            "build",
            HERE / "Validator",
            "--artifacts-path",
            CACHE / "build",
            "--source",
            Path.home() / ".nuget/packages",
        ],
        env={
            **os.environ,
            "DOTNET_GENERATE_ASPNET_CERTIFICATE": "false",
            "DOTNET_CLI_TELEMETRY_OPTOUT": "1",
        },
        capture_output=True,
        check=True,
        timeout=120,
    )
    return doctor()


def inventory(doc):
    styles = []
    if "word/styles.xml" in doc:
        for s in xml(doc["word/styles.xml"]).findall(W + "style"):
            if s.get(W + "type") != "paragraph":
                continue
            name = s.find(W + "name")
            fonts = s.find(W + "rPr/" + W + "rFonts")
            styles.append(
                {
                    "id": s.get(W + "styleId"),
                    "name": name.get(W + "val") if name is not None else None,
                    "fonts": {ET.QName(k).localname: v for k, v in fonts.attrib.items()}
                    if fonts is not None
                    else {},
                }
            )
    return {
        "controls": [
            {
                "part": n,
                "tag": tag_of(a),
                "bound": a.find(W + "sdtPr/" + W + "dataBinding") is not None,
            }
            for n, d in stories(doc)
            for a in d.iter(W + "sdt")
            if tag_of(a)
        ],
        "styles": styles,
        "pending": pending(doc),
    }


def gate(doc, fmt="docx"):
    errors = structure(doc, fmt)
    if not errors:
        errors = sdk(doc, fmt)
    return errors


def preview(doc, output):
    # Only called on an explicitly authorised, placeholder-only copy.
    folder = Path.home() / "Library/Containers/com.microsoft.Word/Data/tmp"
    if not folder.is_dir() or not shutil.which("osascript"):
        raise ValueError("WORD_ENV")
    with tempfile.TemporaryDirectory(prefix="office-qa-", dir=folder) as tmp:
        src = Path(tmp) / (Path(tmp).name + ".docx")
        pdf = src.with_suffix(".pdf")
        write(src, package(doc))
        subprocess.run(
            ["osascript", HERE / "preview.applescript", src, src.name, pdf],
            capture_output=True,
            timeout=115,
            check=True,
        )
        data = pdf.read_bytes()
        if not data.startswith(b"%PDF-") or b"%%EOF" not in data[-1024:]:
            raise ValueError("INCOMPLETE_PDF")
        write(output, data)
    return {
        "preview_sha256": hashlib.sha256(data).hexdigest(),
        "document": digest(doc),
        "status": "visual_review_required",
    }


def read_json(path):
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise TypeError("EXPECTED_OBJECT")
    return value


IDENTITY = {"Name", "Class", "StudentID", "Teacher", "School", "Author", "Email"}


def draft(doc, fields, meta):
    tags = {tag_of(c) for _, root in stories(doc) for c in root.iter(W + "sdt")}
    for key in IDENTITY:
        placeholder = "{{" + key + "}}"
        if fields.get(key, placeholder) != placeholder:
            raise ValueError("PRIVATE_INPUT")
        if key in tags:
            fields[key] = placeholder
    if CORE in doc:
        meta.update({"creator": "{{Name}}", "lastModifiedBy": "{{Name}}"})
    fill(doc, fields, meta)


def ready(doc, extra=()):
    identity = IDENTITY.union(extra)
    fields = set(pending(doc))
    if not fields or fields - identity or "MALFORMED" in fields:
        raise ValueError("UNFILLED_OR_MISSING_IDENTITY")
    for _, root in stories(doc):
        if root.find(".//" + W + "showingPlcHdr") is not None:
            raise ValueError("UNFILLED_CONTROL")
        for ctrl in root.iter(W + "sdt"):
            tag = tag_of(ctrl)
            if tag in identity and not TOKEN.fullmatch(
                "".join(t.text or "" for t in ctrl.iter(W + "t"))
            ):
                raise ValueError("PRIVATE_CONTROL")
    for n, data in doc.items():
        if n.endswith(".xml"):
            text = "".join(xml(data).itertext())
            if re.search(
                r"[\w.+-]+@[\w.-]+\.\w+|(?:学\s*号|姓\s*名|身份证号|Student\s*ID)\s*[:：]?\s*[A-Za-z0-9\u3400-\u9fff]{2,}|/Users/[^/]+/",
                text,
                re.IGNORECASE,
            ):
                raise ValueError("PRIVATE_TEXT")
    if CORE in doc:
        core = xml(doc[CORE])
        for key in ("creator", "lastModifiedBy"):
            if core.findtext(META[key]) not in (None, "", "{{Name}}"):
                raise ValueError("PRIVATE_METADATA")


def check_embedded(doc, report):
    pending_fields = set()
    for name, data in doc.items():
        if not re.fullmatch(r"ppt/embeddings/[^/]+\.xlsx", name):
            continue
        book = load(io.BytesIO(data))
        errors = gate(book, "xlsx")
        if errors:
            report["errors"].extend({**issue, "embedded": name} for issue in errors)
            continue
        stats = review.workbook(book)
        for key in ("errors", "warnings"):
            report[key].extend({**issue, "embedded": name} for issue in stats[key])
        pending_fields.update(review.placeholders(book))
    return pending_fields


def formula_scan(doc):
    """Run the sibling checker on the same snapshot. Never forward its output."""
    checker = HERE.parents[1] / "minimax-xlsx/scripts/formula_check.py"
    if not checker.is_file():
        raise ValueError("FORMULA_SCAN_MISSING")
    with tempfile.TemporaryDirectory(prefix="formula-check-") as tmp:
        src = Path(tmp) / "input.xlsx"
        write(src, package(doc))
        try:
            result = subprocess.run(
                [sys.executable, "-IB", checker, src, "--json"],
                check=False,
                cwd=tmp,
                capture_output=True,
                timeout=30,
            )
            scan = json.loads(result.stdout)
            names, count, errors = (
                scan["sheets_checked"],
                scan["formula_count"],
                scan["errors"],
            )
            if (
                not isinstance(names, list)
                or not all(isinstance(n, str) for n in names)
                or type(count) is not int
                or count < 0
                or not isinstance(errors, list)
                or not all(isinstance(e["type"], str) for e in errors)
                or scan["error_count"] != len(errors)
                or result.returncode != int(bool(errors))
            ):
                raise ValueError
        except (ValueError, KeyError, TypeError, subprocess.TimeoutExpired):
            raise ValueError("FORMULA_SCAN_FAILED") from None
    return scan


def execute(args):
    mode = args.command
    if mode == "check" and args.formula_check and args.input.suffix.lower() != ".xlsx":
        raise ValueError("XLSX_REQUIRED")
    if mode == "doctor" and args.fonts:
        result = font_probe.probe()
        return result, {"ok": 0, "unavailable": 2}.get(result["status"], 1)
    if mode in ("doctor", "setup"):
        return (doctor if mode == "doctor" else setup)(), 0
    if mode == "template":
        doc = blank(read_json(args.input))
    else:
        doc = load(args.input)
    fmt = args.input.suffix.lower().lstrip(".")
    if mode == "metadata":
        if fmt not in ("docx", "dotx", "pptx", "xlsx"):
            raise ValueError("UNSUPPORTED_FORMAT")
        return metadata(doc, load(args.before) if args.before else None), 0
    if fmt in ("pptx", "xlsx"):
        if mode != "check":
            raise ValueError("CHECK_ONLY")
        errors = gate(doc, fmt)
        if errors:
            return {"status": "blocked", "errors": errors}, 1
        if fmt == "pptx":
            report = review.slides(doc)
        else:
            scan = formula_scan(doc) if args.formula_check else None
            report = review.workbook(doc, formula_scan=scan)
        fields = review.placeholders(doc)
        if fmt == "pptx":
            fields.update(check_embedded(doc, report))
        count = len(fields)
        if args.require_filled and count:
            report["errors"].append({"rule": "UNRESOLVED"})
        blocked = bool(report["errors"])
        return {
            "status": "blocked" if blocked else "formal_checks_only",
            "format": fmt,
            "pending_count": count,
            **report,
        }, int(blocked)
    if mode == "inspect":
        return inventory(doc), 0
    if mode == "draft":
        fields = read_json(args.content)
        meta = read_json(args.metadata) if args.metadata else {}
        draft(doc, fields, meta)
    if mode == "fix":
        lint(doc, fix=True)
    if mode == "final":
        receipt = read_json(args.receipt)
        confirm(doc, receipt["document"])
        ready(doc, receipt.get("private_fields", []))
        if (
            hashlib.sha256(args.pdf.read_bytes()).hexdigest()
            != receipt["preview_sha256"]
        ):
            raise ValueError("PREVIEW_MISMATCH")
        if not args.profile.is_file() or args.profile.stat().st_mode & 0o077:
            raise ValueError("PRIVATE_PERMISSIONS")
        values = read_json(args.profile)
        if set(values) != set(pending(doc)) or any(
            not isinstance(v, str)
            or not v.strip()
            or any(c in v for c in ("{{", "}}", "\n", "\r", "\t"))
            for v in values.values()
        ):
            raise ValueError("PRIVATE_FIELDS")
        fill(doc, values, {})
        if pending(doc):
            raise ValueError("UNRESOLVED")
    errors = gate(doc)
    if errors:
        return {"status": "blocked", "errors": errors}, 1
    if mode == "check":
        warnings = lint(doc)
        unresolved = pending(doc)
        return {
            "status": "formal_checks_only",
            "pending": unresolved,
            "warnings": warnings,
        }, int(bool(unresolved) and args.require_filled)
    if mode == "preview":
        ready(doc, args.private_field)
        if (
            MAIN not in doc
            or (TYPE + "document.main+xml").encode() not in doc[CT]
            or args.output.suffix.lower() != ".pdf"
        ):
            raise ValueError("PLACEHOLDER_DOCX_REQUIRED")
        return {**preview(doc, args.output), "private_fields": args.private_field}, 0
    expected = ".dotx" if (TYPE + "template.main+xml").encode() in doc[CT] else ".docx"
    if args.output.suffix.lower() != expected:
        raise ValueError("EXTENSION")
    write(args.output, package(doc))
    if mode == "final":
        return {
            "status": "manual_review_required",
            "message": "请本人打开最终文件，检查署名、分页和版面。",
        }, 0
    return {"status": "draft", "pending": pending(doc), "document": digest(doc)}, 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for cmd in (
        "doctor",
        "setup",
        "inspect",
        "metadata",
        "template",
        "draft",
        "check",
        "fix",
        "preview",
        "final",
    ):
        p = sub.add_parser(cmd)
        if cmd == "doctor":
            p.add_argument(
                "--fonts",
                action="store_true",
                help="Probe macOS LibreOffice with a synthetic document",
            )
        if cmd in ("doctor", "setup"):
            continue
        p.add_argument("input", type=Path)
        if cmd == "metadata":
            p.add_argument("--before", type=Path)
        if cmd not in ("inspect", "check", "metadata"):
            p.add_argument("output", type=Path)
        if cmd == "draft":
            p.add_argument("--content", type=Path, required=True)
            p.add_argument("--metadata", type=Path)
        if cmd == "check":
            p.add_argument("--require-filled", action="store_true")
            p.add_argument(
                "--formula-check",
                action="store_true",
                help="Cross-check a redacted XLSX with minimax-xlsx",
            )
        if cmd == "preview":
            p.add_argument("--placeholder-only", action="store_true", required=True)
            p.add_argument("--private-field", action="append", default=[])
        if cmd == "final":
            for field in ("receipt", "pdf", "profile"):
                p.add_argument("--" + field, type=Path, required=True)
            p.add_argument("--reviewed", action="store_true", required=True)
    args = parser.parse_args()
    try:
        result, status = execute(args)
    except (
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        IndexError,
        OSError,
        ET.Error,
        BadZipFile,
        subprocess.SubprocessError,
    ) as e:
        code = (
            str(e)
            if type(e) is ValueError and re.fullmatch("[A-Z_0-9]+", str(e))
            else type(e).__name__
        )
        result, status = {"status": "blocked", "reason": code}, 2
    print(json.dumps(result, ensure_ascii=False))
    return status


if __name__ == "__main__":
    sys.exit(main())
