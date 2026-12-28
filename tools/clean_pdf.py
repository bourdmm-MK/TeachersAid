"""Remove the hidden equation attachments that Word puts into a PDF (equation-1.xml, ...), and the order to open the attachments panel.
Marianna, 2026-12-27: she does not want to see "hidden attachments" in the solutions. Nothing on the pages changes.

    python -X utf8 tools/clean_pdf.py <file.pdf> [...]        writes over the file, only after checking that every page looks the same
"""
import os
import re
import sys
import tempfile

import pymupdf


def clean(path):
    d = pymupdf.open(path)
    names = d.embfile_names()
    panel = d.xref_get_key(d.pdf_catalog(), "PageMode")[1] == "/UseAttachments"
    if not names and not panel:
        return "nothing hidden"
    other = [n for n in names if not re.fullmatch(r"equation-\d+\.xml", n)]
    if other:
        return f"NOT touched, it has real attachments: {other[:5]}"
    for x in range(1, d.xref_length()):
        if "AF" in d.xref_get_keys(x):
            d.xref_set_key(x, "AF", "null")
    cat = d.pdf_catalog()
    if d.xref_get_key(cat, "Names")[0] != "null":
        d.xref_set_key(cat, "Names/EmbeddedFiles", "null")
    d.xref_set_key(cat, "PageMode", "/UseNone")
    fd, tmp = tempfile.mkstemp(suffix=".pdf")
    os.close(fd)
    d.save(tmp, garbage=1, deflate=True)
    d.close()
    a, b = pymupdf.open(path), pymupdf.open(tmp)
    same = len(a) == len(b) and b.embfile_count() == 0 and all(
        p.get_text() == q.get_text() and p.get_pixmap(dpi=70).samples == q.get_pixmap(dpi=70).samples for p, q in zip(a, b))
    a.close(), b.close()
    if same:
        with open(tmp, "rb") as s:
            data = s.read()
        with open(path, "wb") as t:
            t.write(data)
    os.remove(tmp)
    return f"{len(names)} hidden attachments removed" if same else "NOT touched: the result was not identical"


if __name__ == "__main__":
    for f in sys.argv[1:]:
        print(os.path.basename(f), "|", clean(f))
