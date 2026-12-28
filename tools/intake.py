"""The first step with every new batch: opens the zip files and brings all pages to A4 width (her rule, 2026-12-26: always, by itself).

intake.py FOLDER WORK [PREFIX]
For every zip in FOLDER: a folder beside it with the zip's name and its files. Then every PDF there gets pages of A4 width; pictures become PDF.
A folder that is already open is not opened again, only its pages are checked. The zip files stay: they hold the originals.
WORK/sub gets one PDF per student under an anonymous code (PREFIX01, ...), several files of one student joined; WORK/table.json = code to files.
Only codes are printed. WORK must be inside `work/` (never in git): the table holds names of files with ID numbers.
"""
import io
import json
import pathlib
import re
import sys
import zipfile

import pymupdf

from a4 import a4, closed_notes

PICTURES = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"}


def unzip(z):
    """The files of one zip in a folder of its own; every file is checked against its size in the zip."""
    to = z.with_suffix("")
    if to.exists() and any(to.iterdir()):
        return to
    to.mkdir(exist_ok=True)
    with zipfile.ZipFile(z) as f:
        items = [i for i in f.infolist() if not i.is_dir() and not i.filename.startswith("__MACOSX")]
        for i in items:
            name = i.filename if i.flag_bits & 0x800 else i.filename.encode("cp437", "replace").decode("cp862", "replace")  # old zip: Hebrew names
            p = to / re.sub(r'[<>:"|?*]', "_", pathlib.PurePosixPath(name.replace("\\", "/")).name)
            if p.exists():
                raise SystemExit(f"two files with the same name in {z.name}")
            p.write_bytes(f.read(i))
            if p.stat().st_size != i.file_size:
                raise SystemExit(f"a file came out incomplete from {z.name}")
    return to


def resize(p):
    """A4 width for one submitted PDF, in place. True if it was changed."""
    d = pymupdf.open(stream=p.read_bytes(), filetype="pdf")
    if d.needs_pass:
        return None
    e = a4(d)
    if e is d:
        return False
    out = io.BytesIO()
    e.save(out, garbage=1, deflate=True)
    if len(pymupdf.open(stream=out.getvalue(), filetype="pdf")) != len(d):
        raise SystemExit("pages were lost while resizing")
    p.write_bytes(out.getvalue())
    return True


def intake(folder, work, prefix="s"):
    folder, work = pathlib.Path(folder), pathlib.Path(work)
    (work / "sub").mkdir(parents=True, exist_ok=True)
    if (work / "table.json").exists():
        raise SystemExit("this work folder already has a table; codes must not move. Use a new folder.")
    groups = [unzip(z) for z in sorted(folder.glob("*.zip"))]
    groups = sorted(set(groups) | {p for p in folder.iterdir() if p.is_dir()})
    table, n = {}, 0
    for g in groups:
        students, resized = {}, 0
        for p in sorted(g.iterdir()):
            s = re.search(r"\d{9}", p.name)
            students.setdefault(s.group() if s else p.name, []).append(p)
        for files in students.values():
            n += 1
            code, whole = f"{prefix}{n:02}", pymupdf.open()
            for p in files:
                kind = p.suffix.lower()
                if kind in PICTURES:
                    whole.insert_pdf(a4(pymupdf.open("pdf", pymupdf.open(p).convert_to_pdf())))
                elif kind == ".pdf":
                    with pymupdf.open(p) as d:  # before resize(), which draws the notes into the page
                        for page, text in [] if d.needs_pass else closed_notes(d):
                            print(code, "STUDENT'S CLOSED NOTE, page", page, "of file", files.index(p) + 1, "|", text)
                    r = resize(p)
                    resized += bool(r)
                    if r is None:
                        print(code, "LOCKED with a password, not read")
                    else:
                        whole.insert_pdf(pymupdf.open(p))
                else:
                    print(code, "NOT READ, a file of type", kind)
            if len(whole):
                whole.save(work / "sub" / f"{code}.pdf", garbage=1, deflate=True)
            if len(files) > 1:
                print(code, "joined from", len(files), "files,", len(whole), "pages")
            table[code] = {"group": g.name, "files": [str(p) for p in files]}
        print(g.name, "| files", sum(map(len, students.values())), "| students", len(students), "| resized to A4 width", resized)
    (work / "table.json").write_text(json.dumps(table, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    intake(*sys.argv[1:4])
