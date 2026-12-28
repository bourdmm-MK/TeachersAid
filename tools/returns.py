"""What has to go back to the students: reads the grade table on page 1 of every checked file in a `good` folder.

    returns.py "<...>/good"                 list: ID, grades, sum, the keys to press on Opal, size, warnings
    returns.py "<...>/good" --returned      the same for the files already in good/הוחזר
    returns.py "<...>/good" --move ID ...   move these files to good/הוחזר (only after they were seen attached on Opal)

The output holds ID numbers: for the terminal only, never in git or in the chat.
"""
import argparse
import re
import sys
from pathlib import Path

import pymupdf

RETURNED = "הוחזר"
LIMIT_MB = 10          # the browser tool cannot upload more; she attaches those herself


def student_id(path):
    m = re.search(r"-(\d{9})-", path.name)
    return m.group(1) if m else None


def grades(path):
    """[(question, grade)] from the table on page 1; questions must run 1, 2, 3...
    With a cancelled question the row is "17 × 1.25 = 21.25 → 22": the grade is the points at its end, rounded up, and the cancelled one is 0 (left empty)."""
    with pymupdf.open(path) as doc:
        text = doc[0].get_text()
    m = re.search(r"מספר\s+שאלה\s+ציון", text)
    out, at = [], m.end() if m else len(text)
    while r := re.compile(rf"\s*{len(out) + 1}(?:\s*(בוטלה)|\s+\d+ × [\d.]+ = (?:[\d.]+ → )?(\d+(?:\.\d+)?)|\s+(\d+(?:\.\d+)?))(?=\s|$)").match(text, at):
        out.append((len(out) + 1, "0" if r[1] else r[2] or r[3]))
        at = r.end()
    return out


def cancelled(path):
    """The final grade on the cover when a question was cancelled, else None."""
    with pymupdf.open(path) as doc:
        text = doc[0].get_text()
    m = re.search(r"ציון\s+סופי\s*(\d+)", text)
    return (int(m[1]) if m else -1) if "בוטלה" in text else None


def keys(gr):
    """Key presses from the first grade box on: a 0 is left empty; all zeros -> 1 in the first question only (rule 47)."""
    vals = [g for _, g in gr]
    if all(float(v) == 0 for v in vals):
        vals = ["1"] + ["0"] * (len(vals) - 1)
    return " ".join(" ".join([*("" if float(v) == 0 else v), "Tab"]) for v in vals)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", type=Path)
    ap.add_argument("--returned", action="store_true")
    ap.add_argument("--move", nargs="+", metavar="ID")
    a = ap.parse_args()
    if a.folder.name != "good" or not a.folder.is_dir():
        sys.exit("give the group's `good` folder: only files she approved go back")
    done = a.folder / RETURNED

    if a.move:
        done.mkdir(exist_ok=True)
        for sid in a.move:
            hits = [p for p in a.folder.glob("*.pdf") if student_id(p) == sid]
            if len(hits) != 1:
                there = any(student_id(p) == sid for p in done.glob("*.pdf"))
                print(sid, "already in הוחזר" if there and not hits else f"NOT MOVED: {len(hits)} files")
            elif (done / hits[0].name).exists():
                print(sid, "NOT MOVED: a file with this name is already there")
            else:
                hits[0].rename(done / hits[0].name)
                print(sid, "moved")
        return

    files = sorted((done if a.returned else a.folder).glob("*.pdf"))
    seen, lengths = {}, {}
    for p in files:
        sid, gr, mb = student_id(p), grades(p), p.stat().st_size / 2 ** 20
        warn = []
        if not sid:
            warn.append("NO ID IN FILE NAME")
        if not gr:
            warn.append("NO GRADE TABLE")
        final = cancelled(p)
        if final is not None:
            same = sum(float(g) for _, g in gr) == final
            warn.append(f"CANCELLED QUESTION: points with weight, final grade {final}" if same else f"STOP: the points do not add up to the final grade {final}, or are not whole")
        if sid in seen:
            warn.append("SECOND FILE OF THIS STUDENT")
        if mb > LIMIT_MB:
            warn.append("OVER 10 MB: she attaches")
        seen[sid] = p
        lengths.setdefault(len(gr), []).append(sid)
        total = sum(float(g) for _, g in gr)
        print(f"{sid} | {','.join(g for _, g in gr)} = {total:g} | {keys(gr) if gr else '-'} | {mb:.1f} MB | {'; '.join(warn)}")
    print(f"{len(files)} files; number of questions: {({n: len(s) for n, s in lengths.items()})}")
    if len(lengths) > 1:
        print("WARNING: not the same number of questions in every file")


main()
