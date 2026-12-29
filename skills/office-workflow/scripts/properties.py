"""Compare selected package properties locally, reporting only fixed categories."""

import io
from collections import defaultdict

from parts import CORE, ET, load, xml

FIELDS = {
    CORE: {
        "creator",
        "lastModifiedBy",
        "created",
        "modified",
        "revision",
        "title",
        "description",
        "subject",
        "identifier",
        "keywords",
        "category",
    },
    "docProps/app.xml": {
        "Application",
        "AppVersion",
        "Company",
        "Manager",
        "Template",
        "HyperlinkBase",
    },
}


def inventory(doc, *, embedded=False):
    values = defaultdict(list)
    for part, data in sorted(doc.items()):
        if part in FIELDS:
            for node in xml(data).iterchildren(ET.Element):
                key = ET.QName(node).localname
                if key in FIELDS[part]:
                    values[key].append("".join(node.itertext()))
                else:
                    values["otherProperties"].append(ET.tostring(node))
        elif part == "docProps/custom.xml":
            values["customProperties"].append(data)
        elif part.startswith("customXml/") and part.endswith(".xml"):
            values["customXml"].append((part, data))
        elif part.endswith(".rels"):
            for link in xml(data):
                if link.get("TargetMode") == "External":
                    values["externalRelationships"].append(
                        (part, link.get("Type"), link.get("Target"))
                    )
        elif "/embeddings/" in part:
            if not embedded and part.lower().endswith((".xlsx", ".docx", ".pptx")):
                nested = inventory(load(io.BytesIO(data)), embedded=True)
                for key, items in nested.items():
                    values["embedded." + key].append((part, items))
            else:
                values["uninspectedEmbeddings"].append((part, data))
    return values


def metadata(doc, before=None):
    current = inventory(doc)
    previous = inventory(before) if before is not None else {}
    fields = {}
    for key in sorted(current.keys() | previous.keys()):
        if before is None:
            fields[key] = "present"
        elif key not in previous:
            fields[key] = "added"
        elif key not in current:
            fields[key] = "removed"
        elif current[key] != previous[key]:
            fields[key] = "changed"
    return {"status": "metadata_only", "fields": fields}
