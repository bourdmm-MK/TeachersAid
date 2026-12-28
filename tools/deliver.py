"""Puts a checked file in its group folder without ever writing over the teacher's own change.

deliver.py NEW.pdf GROUP_FOLDER/NAME.pdf [LAST.pdf]
LAST = the copy delivered before. Needed when the file is already there: it is replaced only if it still looks the same as LAST.
A file over the 10 MB the browser tool can upload (Marianna, 2026-12-27): the full-size checked file goes to GROUP_FOLDER/Originals/ and a
smaller copy (shrink.py) takes its place in the group folder. Shrinking happens once, here, after the checking is finished.
A student's tablet app may keep the handwriting as PDF annotations, which open a comments panel. Marianna, 2026-12-27: she must not see it, so
bake() makes them part of the page (never deletes them) before the file is delivered.
A file from a work folder (FOLDER/out/CODE.pdf beside FOLDER/checks/CODE.json) is not delivered while about.py finds a comment in the wrong place.
Nothing in a `good` folder is ever touched. A file open at her side is reported, not copied under another name.
"""
import pathlib
import shutil
import sys
import tempfile

import pymupdf

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import about  # noqa: E402
from a4 import closed_notes  # noqa: E402
from shrink import LIMIT, shrink  # noqa: E402


def looks(path):
    with pymupdf.open(path) as d:
        return [p.get_pixmap(dpi=50).samples for p in d]


def bake(path, folder):
    """The file itself, or a copy with its annotations drawn into the page. Second value: notes whose text is not visible on the page."""
    path = pathlib.Path(path)
    with pymupdf.open(path) as d:
        if not any(True for p in d for _ in p.annots()):
            return path, []
        notes = sorted({n for n, _ in closed_notes(d)})
        d.bake(annots=True, widgets=False)
        if any(True for p in d for _ in p.annots()):
            raise RuntimeError("annotations left after bake")
        folder = pathlib.Path(folder)
        folder.mkdir(exist_ok=True)
        out = folder / path.name
        d.save(out, garbage=1, deflate=True)
    return out, notes


def small(path, folder):
    """The file itself, or a smaller copy of it when it is over the limit."""
    path = pathlib.Path(path)
    if path.stat().st_size < LIMIT:
        return path
    out = pathlib.Path(folder) / path.name
    shrink(str(path), str(out))
    return out


def deliver(new, target, last=None):
    new = pathlib.Path(new)
    if new.parent.name == "out" and (new.parent.parent / "checks" / f"{new.stem}.json").exists():
        if wrong := about.check(new.parent.parent, new.stem):
            return "\n   ".join(["NOT DELIVERED, a comment in the wrong place:", *wrong])
    with tempfile.TemporaryDirectory() as t:
        (pathlib.Path(t) / "last").mkdir()
        return _deliver(new, target, last, pathlib.Path(t))


def _deliver(new, target, last, tmp):
    new, target = pathlib.Path(new), pathlib.Path(target)
    if "good" in target.parts or (target.parent / "good" / target.name).exists() or (target.parent / "good" / "הוחזר" / target.name).exists():
        return "in good, not touched"
    if target.exists():
        if last is None:
            return "already there; give LAST to replace it"
        now = looks(target)
        flat = bake(last, tmp / "flat")[0]
        if now != looks(last) and now != looks(flat) and now != looks(small(flat, tmp / "last")):
            return "changed since the last delivery (by her?), not touched"
    new, notes = bake(new, tmp / "baked")
    send = small(new, tmp)
    full = target.parent / "Originals" / target.name
    try:
        if send != new or full.exists():  # full size first, so it is never lost
            full.parent.mkdir(exist_ok=True)
            shutil.copyfile(new, full)
            if full.read_bytes() != new.read_bytes():
                return "COPY FAILED"
        shutil.copyfile(send, target)
    except OSError:
        return "open at her side, not replaced"
    if target.read_bytes() != send.read_bytes():
        return "COPY FAILED"
    note = f", CHECK pages {notes}: a sticky note's text is no longer readable" if notes else ""
    if send == new:
        return "delivered" + note
    over = "" if send.stat().st_size < LIMIT else ", STILL OVER 10 MB: she attaches"
    return f"delivered smaller ({new.stat().st_size / 1e6:.0f} -> {send.stat().st_size / 1e6:.1f} MB), full size in Originals{over}{note}"


if __name__ == "__main__":
    print(deliver(*sys.argv[1:4]))
