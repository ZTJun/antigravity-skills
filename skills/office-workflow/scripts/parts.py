"""Read-only OPC input; transform a separate in-memory copy."""

import io
import re
from copy import deepcopy
from zipfile import ZIP_DEFLATED, ZipFile

from lxml import etree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
M = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
REL = "http://schemas.openxmlformats.org/package/2006/relationships"
CP = "{http://schemas.openxmlformats.org/package/2006/metadata/core-properties}"
DC = "{http://purl.org/dc/elements/1.1/}"
CT = "[Content_Types].xml"
MAIN = "word/document.xml"
CORE = "docProps/core.xml"
TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml."
TOKEN = re.compile(r"\{\{([A-Za-z_][\w.-]*)\}\}")
META = {
    k: DC + k
    for k in ("creator", "title", "subject", "description", "language", "identifier")
}
META.update({k: CP + k for k in ("lastModifiedBy", "category", "keywords")})


def xml(data):
    node = ET.fromstring(data, ET.XMLParser(resolve_entities=False, no_network=True))
    if node.getroottree().docinfo.doctype:
        raise ValueError("DTD")
    return node


def dump(node):
    return ET.tostring(node, encoding="UTF-8", xml_declaration=True, standalone=True)


def load(path):
    with ZipFile(path) as z:
        names = z.namelist()
        if (
            len(set(names)) != len(names)
            or sum(i.file_size for i in z.infolist()) > 256 * 1024**2
        ):
            raise ValueError("PACKAGE_LIMIT")
        if any(n.startswith("/") or ".." in n.split("/") or "\\" in n for n in names):
            raise ValueError("PART_NAME")
        return {n: z.read(n) for n in names if not n.endswith("/")}


def package(doc):
    buf = io.BytesIO()
    with ZipFile(buf, "w", ZIP_DEFLATED) as z:
        for name, data in sorted(doc.items()):
            z.writestr(name, data)
    return buf.getvalue()


def blank(spec):
    """Minimal editable DOTX for written requirements. Units: pt, margins in mm."""
    if set(spec) - {"font", "western", "size", "line", "margin_mm", "indent_chars"}:
        raise ValueError("UNKNOWN_STYLE")
    doc = {
        CT: f'''<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
      <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
      <Default Extension="xml" ContentType="application/xml"/>
      <Override PartName="/{MAIN}" ContentType="{TYPE}template.main+xml"/>
      <Override PartName="/word/styles.xml" ContentType="{TYPE}styles+xml"/>
      <Override PartName="/{CORE}" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
    </Types>'''.encode(),
        "_rels/.rels": f'''<Relationships xmlns="{REL}"><Relationship Id="r1" Target="{MAIN}" Type="{R}/officeDocument"/><Relationship Id="r2" Target="{CORE}" Type="{REL}/metadata/core-properties"/></Relationships>'''.encode(),
        "word/_rels/document.xml.rels": f'<Relationships xmlns="{REL}"><Relationship Id="r1" Target="styles.xml" Type="{R}/styles"/></Relationships>'.encode(),
        CORE: f'<cp:coreProperties xmlns:cp="{CP[1:-1]}" xmlns:dc="{DC[1:-1]}"><dc:creator>{{{{Name}}}}</dc:creator></cp:coreProperties>'.encode(),
    }
    styles = ET.Element(W + "styles", nsmap={"w": W[1:-1]})
    style = ET.SubElement(
        styles,
        W + "style",
        {W + "type": "paragraph", W + "styleId": "Normal", W + "default": "1"},
    )
    ET.SubElement(style, W + "name", {W + "val": "Normal"})
    pp = ET.SubElement(style, W + "pPr")
    ET.SubElement(
        pp,
        W + "spacing",
        {W + "line": str(round(240 * spec.get("line", 1))), W + "lineRule": "auto"},
    )
    ET.SubElement(
        pp,
        W + "ind",
        {W + "firstLineChars": str(round(100 * spec.get("indent_chars", 0)))},
    )
    rp = ET.SubElement(style, W + "rPr")
    ET.SubElement(
        rp,
        W + "rFonts",
        {
            W + "eastAsia": spec["font"],
            W + "ascii": spec["western"],
            W + "hAnsi": spec["western"],
        },
    )
    ET.SubElement(rp, W + "sz", {W + "val": str(round(spec["size"] * 2))})
    doc["word/styles.xml"] = dump(styles)
    margin = round(spec.get("margin_mm", 25.4) * 1440 / 25.4)
    doc[MAIN] = (
        f'<w:document xmlns:w="{W[1:-1]}"><w:body><w:p><w:r><w:t>{{{{Body}}}}</w:t></w:r></w:p><w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="{margin}" w:left="{margin}" w:right="{margin}" w:bottom="{margin}" w:header="720" w:footer="720" w:gutter="0"/></w:sectPr></w:body></w:document>'.encode()
    )
    return doc


def stories(doc):
    for n in doc:
        if re.fullmatch(
            r"word/(document|header\d*|footer\d*|footnotes|endnotes)\.xml", n
        ):
            yield n, xml(doc[n])


def tag_of(ctrl):
    tag = ctrl.find(W + "sdtPr/" + W + "tag")
    return tag.get(W + "val") if tag is not None else None


def pending(doc):
    missing = set()
    for name, data in doc.items():
        if not name.endswith(".xml"):
            continue
        root = xml(data)
        for ctrl in root.iter(W + "sdt"):
            if ctrl.find(W + "sdtPr/" + W + "showingPlcHdr") is not None:
                missing.add(tag_of(ctrl) or "UNTAGGED")
        for text in [
            "".join(root.itertext()),
            *(
                "".join(t.text or "" for t in p.iter(W + "t"))
                for p in root.iter(W + "p")
            ),
        ]:
            missing.update(TOKEN.findall(text))
            if "{{" in TOKEN.sub("", text) or "}}" in TOKEN.sub("", text):
                missing.add("MALFORMED")
    return sorted(missing)


def set_text(t, value):
    t.text = value
    if value != value.strip():
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")


def update_binding(doc, binding, value):
    store = binding.get(W + "storeItemID", "").lower()
    path = binding.get(W + "xpath", "")
    ns = dict(
        re.findall(
            r"""xmlns:([\w.-]+)=['"]([^'"]+)['"]""",
            binding.get(W + "prefixMappings", ""),
        )
    )
    if not re.fullmatch(r"(/\w+:[\w.-]+(?:\[1\])?)+", path) or not store:
        raise ValueError("BINDING_PATH")
    for n in doc:
        if not re.fullmatch(r"customXml/_rels/item\d+\.xml.rels", n):
            continue
        for rel in xml(doc[n]):
            if not rel.get("Type", "").endswith(
                ("/customXmlProps", "/customXmlProperties")
            ):
                continue
            props = xml(doc["customXml/" + rel.get("Target")])
            if (
                props.get(
                    "{http://schemas.openxmlformats.org/officeDocument/2006/customXml}itemID",
                    "",
                ).lower()
                != store
            ):
                continue
            item = n.replace("/_rels/", "/")[:-5]
            root = xml(doc[item])
            nodes = root.xpath(path, namespaces=ns)
            if len(nodes) != 1 or len(nodes[0]):
                raise ValueError("BINDING_TARGET")
            nodes[0].text = value
            doc[item] = dump(root)
            return
    raise ValueError("BINDING_STORE")


def replace_tokens(nodes, values, used):
    text = "".join(n.text or "" for n in nodes)
    matches = [m for m in TOKEN.finditer(text) if m[1] in values]
    if not matches:
        return
    positions = [(i, j) for i, n in enumerate(nodes) for j in range(len(n.text or ""))]
    for match in reversed(matches):
        i, a = positions[match.start()]
        j, b = positions[match.end() - 1]
        tail = nodes[j].text[b + 1 :]
        set_text(
            nodes[i], nodes[i].text[:a] + values[match[1]] + (tail if i == j else "")
        )
        if i != j:
            for node in nodes[i + 1 : j]:
                node.text = ""
            set_text(nodes[j], tail)
        used.add(match[1])


def paragraphs(p, value):
    if p.find(W + "pPr/" + W + "sectPr") is not None or any(
        c.tag not in (W + "r", W + "pPr") for c in p
    ):
        raise ValueError("COMPLEX_PARAGRAPH")
    if any(c.tag not in (W + "t", W + "rPr") for r in p.findall(W + "r") for c in r):
        raise ValueError("COMPLEX_RUN")
    parent = p.getparent()
    for line in value.split("\n"):
        clone = deepcopy(p)
        for attr in list(clone.attrib):
            if ET.QName(attr).localname in ("paraId", "textId"):
                del clone.attrib[attr]
        for i, node in enumerate(clone.iter(W + "t")):
            set_text(node, line if not i else "")
        parent.insert(parent.index(p), clone)
    parent.remove(p)


def fill(doc, values, meta):
    if any(not isinstance(v, str) or not v.strip() for v in values.values()):
        raise ValueError("EMPTY_FIELD")
    used = set()
    doc[CT] = doc[CT].replace(
        (TYPE + "template.main+xml").encode(), (TYPE + "document.main+xml").encode()
    )
    for name, root in stories(doc):
        for p in list(root.iter(W + "p")):
            nodes = [
                n
                for n in p.iter(W + "t")
                if next(n.iterancestors(W + "p")) is p
                and next(n.iterancestors(W + "sdt"), None) is None
            ]
            text = "".join(n.text or "" for n in nodes)
            if TOKEN.search(text) and any(
                n.tag
                in {
                    W + "tab",
                    W + "br",
                    W + "fldChar",
                    W + "fldSimple",
                    W + "hyperlink",
                    M + "oMath",
                    W + "sdt",
                    W + "drawing",
                }
                for n in p.iter()
            ):
                raise ValueError("COMPLEX_PLACEHOLDER")
            token = TOKEN.fullmatch(text)
            if token and "\n" in values.get(token[1], ""):
                paragraphs(p, values[token[1]])
                used.add(token[1])
            else:
                replace_tokens(nodes, values, used)
        for ctrl in root.iter(W + "sdt"):
            tag = tag_of(ctrl)
            token = TOKEN.fullmatch("".join(n.text or "" for n in ctrl.iter(W + "t")))
            key = token[1] if token and token[1] in values else tag
            if not key or key not in values:
                continue
            pr = ctrl.find(W + "sdtPr")
            body = ctrl.find(W + "sdtContent")
            texts = list(body.iter(W + "t"))
            if (
                not texts
                or len(list(body.iter(W + "p"))) > 1
                or body.find(".//" + W + "drawing") is not None
                or body.find(".//" + M + "oMath") is not None
            ):
                raise ValueError("COMPLEX_CONTROL")
            value = values[key]
            if pr.find(W + "dataBinding") is not None:
                update_binding(doc, pr.find(W + "dataBinding"), value)
            for marker in pr.findall(W + "showingPlcHdr"):
                pr.remove(marker)
            if "\n" in value:
                if body.find(W + "p") is None or pr.find(W + "dataBinding") is not None:
                    raise ValueError("INLINE_NEWLINE")
                paragraphs(body.find(W + "p"), value)
            else:
                for i, t in enumerate(texts):
                    set_text(t, value if not i else "")
            used.add(key)
        doc[name] = dump(root)
    if CORE in doc:
        root = xml(doc[CORE])
        replace = list(root)
        for node in replace:
            if node.text:
                replace_tokens([node], values, used)
        for key, value in meta.items():
            node = root.find(META[key])
            if node is None:
                node = ET.SubElement(root, META[key])
            node.text = value
        doc[CORE] = dump(root)
    elif meta:
        raise ValueError("MISSING_CORE")
    if set(values) - used:
        raise ValueError("UNUSED_FIELD")
