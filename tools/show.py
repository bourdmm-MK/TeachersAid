"""Pictures of a student's pages, 3 pages in each.

    show.py CODE            a checked file, with the teacher's marks (held-out files are refused)
    show.py CODE --blind    the same file without her marks (allowed for held-out files too)
    show.py file.pdf        any new submission
"""
import os
import sys

from common import index, sheets, source, work
from strip_ink import strip_file

a = [x for x in sys.argv[1:] if not x.startswith("--")][0]
if a.lower().endswith(".pdf"):
    files = sheets(a, os.path.splitext(os.path.basename(a))[0])
else:
    r = index()[a]
    if "--blind" in sys.argv:
        clean = work("blind", a + ".pdf")
        strip_file(source(r), clean)
        files = sheets(clean, a + "_blind")
    elif r["holdout"] == "1" and "--reveal" not in sys.argv:
        sys.exit("Held out for the blind test. Check it first with --blind; --reveal only after your scores are written down.")
    else:
        files = sheets(source(r), a)
print("\n".join(files))
