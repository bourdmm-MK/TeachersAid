"""Puts a checked file in its group folder without ever writing over the teacher's own change.

deliver.py NEW.pdf GROUP_FOLDER/NAME.pdf [LAST.pdf]
LAST = the copy delivered before. Needed when the file is already there: it is replaced only if it still looks the same as LAST.
Nothing in a `good` folder is ever touched. A file open at her side is reported, not copied under another name.
"""
import pathlib
import shutil
import sys

import pymupdf


def looks(path):
    with pymupdf.open(path) as d:
        return [p.get_pixmap(dpi=50).samples for p in d]


def deliver(new, target, last=None):
    new, target = pathlib.Path(new), pathlib.Path(target)
    if "good" in target.parts or (target.parent / "good" / target.name).exists():
        return "in good, not touched"
    if target.exists():
        if last is None:
            return "already there; give LAST to replace it"
        if looks(target) != looks(last):
            return "changed since the last delivery (by her?), not touched"
    try:
        shutil.copyfile(new, target)
    except OSError:
        return "open at her side, not replaced"
    return "delivered" if target.read_bytes() == new.read_bytes() else "COPY FAILED"


if __name__ == "__main__":
    print(deliver(*sys.argv[1:4]))
