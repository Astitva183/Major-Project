"""One-shot parser. Receive bytes on stdin and emit bounded text only to the parent."""

import io
import json
import logging
import re
import sys
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

MAX_TEXT = 60000
MAX_INFLATED = 12 * 1024 * 1024
WORD = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
DOC_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"


def require(ok):
    if not ok:
        raise ValueError


def docx(data):
    from defusedxml.ElementTree import fromstring

    require(data.endswith(b"\x00\x00") and data[-22:-18] == b"PK\x05\x06")
    with ZipFile(io.BytesIO(data)) as archive:
        entries = archive.infolist()
        require(0 < len(entries) <= 256)
        require(len({i.filename.casefold() for i in entries}) == len(entries))
        require(sum(i.file_size for i in entries) <= MAX_INFLATED)
        for i in entries:
            name = i.filename.casefold()
            require(
                i.compress_type in (ZIP_STORED, ZIP_DEFLATED)
                and not i.flag_bits & 1
                and i.file_size <= 150 * max(1, i.compress_size)
                and not name.startswith("/")
                and ".." not in name.split("/")
                and "\\" not in name
                and not any(x in name for x in ("vbaproject", "embeddings/", "activex/"))
            )
        require(archive.testzip() is None)
        xml = {}
        for i in entries:
            if i.filename.endswith((".rels", ".xml")):
                root = fromstring(archive.read(i), forbid_dtd=True)
                if i.filename.endswith(".rels"):
                    for rel in root:
                        if rel.get("TargetMode", "").lower() == "external":
                            # Hyperlink text is inert. Never follow any target.
                            require(rel.get("Type", "").endswith("/hyperlink"))
                if i.filename in ("word/document.xml", "[Content_Types].xml", "_rels/.rels"):
                    xml[i.filename] = root
        require(
            xml["[Content_Types].xml"].tag
            == "{http://schemas.openxmlformats.org/package/2006/content-types}Types"
        )
        require(
            xml["_rels/.rels"].tag
            == "{http://schemas.openxmlformats.org/package/2006/relationships}Relationships"
        )
        require(
            any(
                e.get("PartName") == "/word/document.xml" and e.get("ContentType") == DOC_TYPE
                for e in xml["[Content_Types].xml"]
            )
        )
        require(
            any(
                e.get("Type", "").endswith("/officeDocument")
                and e.get("Target", "").lstrip("/") == "word/document.xml"
                for e in xml["_rels/.rels"]
            )
        )
        document = xml["word/document.xml"]
        require(document.tag == WORD + "document")
        body = document.find(WORD + "body")
        require(body is not None)
        lines = []
        for p in body.iter(WORD + "p"):
            lines.append(
                "".join(
                    (e.text or "")
                    if e.tag == WORD + "t"
                    else "\n"
                    if e.tag in (WORD + "br", WORD + "cr", WORD + "tab")
                    else ""
                    for e in p.iter()
                )
            )
        return "\n".join(lines)


def pdf(data):
    from pypdf import PdfReader

    require(re.match(rb"%PDF-(?:1\.[0-7]|2\.0)[\r\n]", data) and data.rstrip().endswith(b"%%EOF"))
    reader = PdfReader(io.BytesIO(data), strict=True)
    require(not reader.is_encrypted)
    root = reader.root_object
    require(not any(key in root for key in ("/OpenAction", "/AA", "/AcroForm")))
    names = root.get("/Names")
    if names:
        require(not any(k in names.get_object() for k in ("/JavaScript", "/EmbeddedFiles")))
    require(1 <= len(reader.pages) <= 12)
    texts = []
    total = 0
    for page in reader.pages:
        require("/AA" not in page)
        for ref in page["/Annots"] if "/Annots" in page else []:
            note = ref.get_object()
            require("/AA" not in note and note.get("/Subtype") != "/FileAttachment")
            if "/A" in note:
                require(note["/A"].get("/S") in ("/URI", "/GoTo"))
        contents = page.get_contents()
        if contents is not None:
            total += len(contents.get_data())
            require(total <= MAX_INFLATED)
        texts.append(page.extract_text())
        require(sum(map(len, texts)) <= MAX_TEXT)
    return "\n".join(texts)


def main():
    logging.disable(logging.CRITICAL)
    if sys.platform != "win32":
        import resource

        resource.setrlimit(resource.RLIMIT_CPU, (4, 5))
        resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        if sys.platform == "linux":
            resource.setrlimit(resource.RLIMIT_AS, (384 << 20, 384 << 20))
    try:
        data = sys.stdin.buffer.read(2 * 1024 * 1024 + 1)
        require(0 < len(data) <= 2 * 1024 * 1024)
        text = (pdf if sys.argv[1] == "pdf" else docx)(data)
        require(len(text) <= MAX_TEXT)
        print(json.dumps(text))
    except ImportError:
        sys.exit(3)
    except Exception:
        sys.exit(2)


if __name__ == "__main__":
    main()
