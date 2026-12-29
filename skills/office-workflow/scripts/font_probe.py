"""Opt-in macOS headless LibreOffice probe. Only synthetic text is rendered."""

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

# PostScript names in the exported PDF differ from macOS family names.
FACES = {
    "PingFang SC": "PingFangSC-Regular",
    "Songti SC": "STSongti-SC-Regular",
    "Times New Roman": "TimesNewRomanPSMT",
    "Helvetica Neue": "HelveticaNeue",
}


def sample():
    faces, styles, lines = [], [], []
    for i, family in enumerate(FACES):
        faces.append(
            f"""<style:font-face style:name="f{i}" svg:font-family="'{family}'"/>"""
        )
        styles.append(
            f'<style:style style:name="p{i}" style:family="paragraph">'
            f'<style:text-properties style:font-name="f{i}" style:font-name-asian="f{i}"/>'
            "</style:style>"
        )
        text = "字体测试" if family.endswith(" SC") else "Office Test"
        lines.append(f'<text:p text:style-name="p{i}">{text}</text:p>')
    return f"""<?xml version="1.0" encoding="UTF-8"?>
    <office:document xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"
        xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"
        xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0"
        xmlns:svg="urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0"
        office:version="1.3" office:mimetype="application/vnd.oasis.opendocument.text">
        <office:font-face-decls>{"".join(faces)}</office:font-face-decls>
        <office:styles>{"".join(styles)}</office:styles>
        <office:body><office:text>{"".join(lines)}</office:text></office:body></office:document>"""


def missing_fonts(listing):
    embedded = set()
    for row in listing.splitlines()[2:]:
        fields = row.split()
        if len(fields) >= 8 and fields[-5] == "yes":
            embedded.add(fields[0].split("+")[-1])
    return [face for face, ps in FACES.items() if ps not in embedded]


def render(folder, soffice, env):
    source = folder / "probe.fodt"
    source.write_text(sample(), encoding="utf-8")
    subprocess.run(
        [
            soffice,
            "-env:UserInstallation=" + (folder / "profile").as_uri(),
            "--headless",
            "--convert-to",
            "pdf",
            "--outdir",
            folder,
            source,
        ],
        env=env,
        capture_output=True,
        timeout=45,
        check=True,
    )
    pdf = source.with_suffix(".pdf")
    if not pdf.is_file() or not pdf.stat().st_size:
        raise ValueError("FONT_PROBE_NO_PDF")
    listing = subprocess.check_output(
        ["pdffonts", pdf], text=True, timeout=10, stderr=subprocess.PIPE
    )
    text = subprocess.check_output(
        ["pdftotext", pdf, "-"], encoding="utf-8", timeout=10, stderr=subprocess.PIPE
    )
    expected = "字体测试 字体测试 Office Test Office Test"
    return {
        "missing": missing_fonts(listing),
        "text_ok": " ".join(text.split()) == expected,
    }


def probe():
    app = Path("/Applications/LibreOffice.app/Contents/MacOS/soffice")
    soffice = str(app) if app.is_file() else shutil.which("soffice")
    missing = [name for name in ("pdffonts", "pdftotext") if not shutil.which(name)]
    if not soffice:
        missing.append("soffice")
    if missing:
        return {"status": "unavailable", "missing": missing}

    def run(env):
        with tempfile.TemporaryDirectory(prefix="office-fonts-") as tmp:
            return render(Path(tmp).resolve(), soffice, env)

    baseline = run(os.environ.copy())
    result = {"status": "ok", "current": baseline}
    if baseline["missing"] or not baseline["text_ok"]:
        result["status"] = "check_fonts"
        if shutil.which("brew"):
            prefix = subprocess.check_output(
                ["brew", "--prefix"], text=True, timeout=10, stderr=subprocess.PIPE
            )
            config = Path(prefix.strip()) / "etc/fonts/fonts.conf"
            if config.is_file():
                trial = run({**os.environ, "FONTCONFIG_FILE": str(config)})
                result["explicit"] = trial
                if not trial["missing"] and trial["text_ok"]:
                    result["status"] = "set_process_fontconfig_file"
    return result
