"""Is every comment beside the thing it is about? (her rule 66, Marianna, 2026-12-27: a comment in the wrong place was a mistake that kept coming back)

about.py FOLDER CODE ...      FOLDER/sub/CODE.pdf + FOLDER/checks/CODE.json + FOLDER/out/CODE.pdf (after batch.py) -> one line for each wrong comment

CHECK.json names, for every "text" comment, the place in the student's work it is about:
    "about": {"3": {"the comment exactly as in pages": [x0, y0, x1, y1], "another comment": "page"}}
The same words twice on one page: a list of boxes, in the order of the comments. The box goes round the student's own line, in the pixels of `pages.py`. "page" = about the whole page, or a question that was not handed in.
A comment fails when it names no place, is too far from it, has the student's writing between, or stands beside another line. A comment whose
words change must name its place again. The program cannot know whether the named place itself is right: look at the whole page for that.
batch.py prints the failures; deliver.py does not deliver a file that has any.
"""
import json
import pathlib
import re
import sys

import numpy as np
import pymupdf

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import mark as M  # noqa: E402

SIDE, UP, CHAIN = 60, 45, 75  # pixels: sideways, above or below, and between marks that stand in a row from the place to the comment


def ink(g, box, n=4, k=75):
    """Rows of the box that hold the student's writing; ruled lines are left out."""
    x0, y0, x1, y1 = [int(v) for v in box]
    x0, y0 = max(x0, 0), max(y0, 0)
    a = g[y0:y1, x0:x1].astype(int)
    if a.shape[0] < 3 or a.shape[1] < 3:
        return np.array([], int)
    paper = np.median(g)
    m = abs(a - np.median(a)) > (k if paper > 150 or paper < 80 else 30)
    m[m.mean(1) > .6] = False
    m[:, m.mean(0) > .6] = False
    return y0 + np.where(m.sum(1) >= n)[0]


def boxes(items):
    """Where our other marks stand."""
    out = []
    for kind, *a in items:
        if kind == "minus":
            out.append((a[0] - 28, a[1] - 28, a[0] + 28, a[1] + 28))
        elif kind in ("ok", "half"):
            out.append((a[0] - 6, a[1] - 28, a[0] + 45, a[1] + 20))
        elif kind in ("ring", "cross", "sign"):
            out.append(tuple(a[:4]))
        elif kind == "missing":
            out.append((min(a[0], a[3]) - 17, min(a[1], a[4]) - 17, max(a[0], a[3]) + 17, max(a[1], a[4]) + 17))
        elif kind == "brace":
            out.append((a[0] - 12, a[1], a[0], a[2]))
        elif kind == "write":
            out.append((a[0] - 4, a[1] - 25, a[0] + 90, a[1] + 8))
        elif kind == "score":
            out.append((a[0], a[1], a[0] + 90, a[1] + 32))
    return out


def gray(page, z):
    """The page as shades of grey, z pixels for a PDF point."""
    p = page.get_pixmap(matrix=pymupdf.Matrix(z, z), colorspace="gray")
    return np.frombuffer(p.samples, np.uint8).reshape(p.height, p.stride)[:, :p.width]


def real(before, after, a, others, resized=False):
    """Where the words of a comment really are: what the checked page adds to the student's page.
    A resized page may sit one pixel aside: that is not new writing. Allowing for it trims the words a little, so its edge is added back."""
    h, w = after.shape
    old = np.full((h + 2, w + 2), int(np.median(before)))  # an added margin is empty paper
    k, m = min(h, before.shape[0]), min(w, before.shape[1])
    old[1:k + 1, 1:m + 1] = before[:k, :m]
    x0, y0, x1, y1 = max(int(a[0]) - 6, 0), max(int(a[1]) - 4, 0), min(int(a[2]) + 6, w), min(int(a[3]) + 70, h)
    now = after[y0:y1, x0:x1].astype(int)
    q = np.ones(now.shape, bool)
    shifts, edge = ((0, 1, 2), 5) if resized else ((1,), 0)
    for i in shifts:
        for j in shifts:
            q &= abs(old[y0 + i:y1 + i, x0 + j:x1 + j] - now) > 45
    for b in others:
        u0, v0, u1, v1 = [max(int(v), 0) for v in (b[0] - x0, b[1] - y0, b[2] - x0, b[3] - y0)]
        q[v0:v1, u0:u1] = False
    rows = np.where(q.sum(1) >= 2)[0]
    if not len(rows):
        return M.filled(*a[:5])
    ends = [i for i in range(1, len(rows)) if rows[i] - rows[i - 1] > 45]
    rows = rows[:ends[0]] if ends else rows  # what follows is another comment further down
    cols = np.where(q[rows[0]:rows[-1] + 1].sum(0) >= 1)[0]
    return x0 + cols[0] - edge, y0 + rows[0] - edge, x0 + cols[-1] + edge, y0 + rows[-1] + edge


def beside(c, t, g):
    for b in ((c[0] - 50, c[1], c[0] - 4, c[3] + 6), (c[2] + 4, c[1], c[2] + 50, c[3] + 6)):
        if len([y for y in ink(g, b, 2, 115) if not t[1] - 3 <= y <= t[3] + 3]) > 8:
            return "it stands beside another line of the student"


def place(c, t, marks, g):
    """None when the comment c stands beside its place t, else what is wrong."""
    ov, oh = min(c[3], t[3]) - max(c[1], t[1]), min(c[2], t[2]) - max(c[0], t[0])
    dx, dy = max(-oh, 0), max(-ov, 0)
    if ov > 0 and oh > 0:
        return None
    if ov >= .3 * min(c[3] - c[1], t[3] - t[1]):  # on the same line
        left, right = (c[2], t[0]) if c[2] <= t[0] else (t[2], c[0])
        y0, y1 = max(c[1], t[1]), min(c[3], t[3])
        at, far, free = left, 0, []
        between = sorted(b for b in marks if b[1] < y1 + 20 and b[3] > y0 - 20 and b[2] > left and b[0] < right)
        for b in between + [(right, 0, right, 0)]:
            if b[0] > at:
                far = max(far, b[0] - at)
                free.append((at, b[0]))
            at = max(at, b[2])
        if far > (SIDE if len(free) < 2 else CHAIN):
            return f"{far:.0f} px sideways from its place"
        if any(b - a > 12 and len(ink(g, (a + 5, y0, b - 5, y1))) > 5 for a, b in free):
            return "something of the student's stands between"
        return None
    if oh > 0:  # above or below
        if dy > UP:
            return f"{dy:.0f} px above or below its place"
        x0, x1 = max(c[0], t[0]), min(c[2], t[2])
        up = c[3] <= t[1]
        y0, y1 = (c[3], t[1]) if up else (t[3], c[1])
        if len(ink(g, (x0, y0 + 5, x1, y1 - 5))) > 5:
            return "a line of the student's stands between"
        o = ink(g, (c[0], c[1] - dy - 60, c[2], c[1] - 3) if up else (c[0], c[3] + 3, c[2], c[3] + dy + 60))
        o = o[[((o >= r - 14) & (o <= r + 14)).sum() >= 12 for r in o]] if len(o) else o
        near = (c[1] - o[-1] if up else o[0] - c[3]) if len(o) else 999
        if near + 4 < dy and dy > 20:
            return f"another line is nearer ({near:.0f} px) than its place ({dy:.0f} px)"
        return beside(c, t, g) if dy > 12 else None
    return beside(c, t, g) if dx <= 40 and dy <= 25 else f"{dx:.0f} px sideways and {dy:.0f} px up or down from its place"


def check(folder, code):
    """What is wrong with the comments of one checked file, a line for each; [] = all right."""
    folder = pathlib.Path(folder)
    spec = json.loads((folder / "checks" / f"{code}.json").read_text(encoding="utf-8"))
    named, bad = spec.get("about", {}), []
    pages = {int(k): v for k, v in spec["pages"].items()}
    with pymupdf.open(folder / "sub" / f"{code}.pdf") as before, pymupdf.open(folder / "out" / f"{code}.pdf") as after:
        gone = set(spec.get("drop", [])) | set(M.empty_pages(before, pages))
        shown = [n for n in spec.get("order") or range(1, len(before) + 1) if n not in gone]
        first = 1 if spec["scores"] else 0  # the cover
        if len(after) != len(shown) + first:
            return [f"{code}: {len(after)} pages in out, {len(shown) + first} expected; run batch.py again"]
        for n, items in pages.items():
            texts = [a[1:] for a in items if a[0] == "text"]
            if not texts:
                continue
            say = lambda what, words: bad.append(f"{code} p{n}: {what} | {words}")
            student, ours = before[n - 1], after[shown.index(n) + first]
            z = M.scale(student)
            margin = sum(a[1] for a in items if a[0] == "margin")
            g, q = gray(student, z), gray(ours, z * (student.rect.width + margin / z) / ours.rect.width)
            resized = abs(ours.rect.width - student.rect.width - margin / z) > .01
            marks = boxes(items)
            for a in texts:
                t = named.get(str(n), {}).get(a[4])
                words = " ".join(re.sub("<[^>]*>", "", a[4]).split())[:30]
                if t and isinstance(t[0], list):  # the same words more than once on the page: a place for each, in their order
                    same = [b for b in texts if b[4] == a[4]]
                    at = next(i for i, b in enumerate(same) if b is a)
                    t = t[at] if at < len(t) else None
                if t == "page":
                    continue
                if not t:
                    say("names no place", words)
                elif not len(ink(g, t)):
                    say("nothing written in the place it names", words)
                elif wrong := place(real(g, q, a, marks + [M.filled(*b[:5]) for b in texts if b is not a], resized), t, marks, g):
                    say(wrong, words)
    return bad


if __name__ == "__main__":
    wrong = [b for code in sys.argv[2:] for b in check(sys.argv[1], code)]
    print(*wrong, f"{len(wrong)} comments in the wrong place", sep="\n")
    sys.exit(bool(wrong))
