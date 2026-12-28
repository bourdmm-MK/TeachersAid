"""Gives every page of a PDF the width of an A4 page, so the cover and the student's pages open at the same size.

a4.py IN.pdf OUT.pdf
Phone photos are often saved with pages 3 to 5 times larger than A4 (her remark, 2026-12-26). Only the size of the sheet changes: the
content, its proportions and the resolution of the photos stay as they are. A landscape page gets the width of a landscape A4.
In all the tools a PDF is saved with garbage=1, never more: 2 to 4 also merge objects, and once pointed a font at a wrong object, so
Acrobat could not read the page (2026-12-27).
"""
import re
import sys

import pymupdf


def width(r):
    return 842 if r.width > r.height else 595


def closed_notes(d):
    """[(page, text)] of notes that open only with a click: once drawn into the page (bake) their text can no longer be read."""
    kinds = ("Text", "Highlight", "Underline", "Squiggly", "StrikeOut", "Caret")
    return [(p.number + 1, a.info["content"].strip()) for p in d for a in p.annots() if a.type[1] in kinds and a.info["content"].strip()]


def a4(d):
    """The same document with pages of one size; the document itself when it already is (up to 3%)."""
    if all(abs(p.rect.width / width(p.rect) - 1) < .03 for p in d):
        return d
    d.bake()  # notes written on the page by hand in a PDF reader become part of it
    new = pymupdf.open()
    for i in range(len(d)):
        d[i].remove_rotation()
        r = d[i].rect
        w = width(r)
        q = new.new_page(width=w, height=r.height * w / r.width)
        q.show_pdf_page(q.rect, d, i)
    return new


def tidy(d):
    """Word hides an equation-N.xml in the PDF for every equation, and saving with PyMuPDF makes Acrobat open a side panel with all of them
    (her remark, 2026-12-26).
    They are taken out and the panel stays closed. The equations on the page are not touched; any other attached file is kept and reported."""
    names = list(d.embfile_names())  # a copy: the list shrinks while files are taken out
    ours = [n for n in names if re.fullmatch(r"equation-\d+\.xml", n)]
    if len(ours) < len(names):
        print("attached files that are not equations, kept:", len(names) - len(ours))
    for n in ours:
        d.embfile_del(n)
    if ours and len(ours) == len(names):
        for x in range(1, d.xref_length()):
            if d.xref_get_key(x, "AF")[0] != "null":
                d.xref_set_key(x, "AF", "null")
    c = d.pdf_catalog()
    if not d.embfile_count():
        kind, names_at = d.xref_get_key(c, "Names")
        if kind == "xref":  # PyMuPDF opens the panel at saving whenever this list exists, even empty
            d.xref_set_key(int(names_at.split()[0]), "EmbeddedFiles", "null")
        elif kind == "dict" and "EmbeddedFiles" in names_at:
            d.xref_set_key(c, "Names/EmbeddedFiles", "null")
        if d.xref_get_key(c, "PageMode")[1] == "/UseAttachments":
            d.xref_set_key(c, "PageMode", "/UseNone")
    return d


if __name__ == "__main__":
    tidy(a4(pymupdf.open(sys.argv[1]))).save(sys.argv[2], garbage=1, deflate=True)
