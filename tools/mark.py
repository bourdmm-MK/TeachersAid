"""Writes a proposed check on a copy of a submission: a cover with the scores, and red marks and comments on the pages.

mark.py SUBMISSION.pdf CHECK.json OUT.pdf        a warning is printed for a comment that covers writing or does not fit
CHECK.json: {"scores": {"1": 18, ...}, "pages": {"1": [["margin", 260], ["score", x, y, "18/20"], ["ok", x, y], ["minus", x, y, 2],
             ["half", x, y], ["write", x, y, "t<sup>2</sup>"], ["brace", x, y0, y1], ["blank"], ["cross", x0, y0, x1, y1],
             ["text", x0, y0, x1, y1, "Hebrew, <sub> allowed"]]}}
"ok" = a tick; "half" = a tick with a slanted line through it: the number is right, its units or symbol are not. "write" = a small correction
written in at the very place (a forgotten square, the right number), its left edge at x and its line at y. "brace" = a bracket that ties one
comment to several lines. "cross" = a line through one wrong word, the right word is written above it with "text". "empty" = you looked at this page and there is
nothing on it, also no faint pencil: it is left out of the checked file (her rule 64; a perfectly plain page is left out by itself).
"blank" = this page has no solution on it (title page, letter), so it needs no mark.
Positions are pixels of the pictures made by `pages.py`. "margin" adds an empty strip of that width on the right of the page (x from the
page's width on), for a page with no free space. "scores": {} = no cover (a further file of the same student).
A cancelled question: "X" as its score (only when all questions are worth 20). The cover then shows score x weight = points, rounded up, with the weight explained.
Scores and circled deductions must agree: every score is the maximum less its circles.
"about": {"1": {"comment": [x0, y0, x1, y1]}} = the student's line every comment is about; checked by `about.py`, see there.
"order": [3, 1, 2] = optional, the pages of the submission in question order, when they were scanned in another order.
"""
import json
import re
import sys
from html import unescape

import pymupdf

from a4 import a4, tidy

RED = (.8, .05, .1)


def scale(page):
    """Pixels of the pictures per PDF point: the long side is 1500; a very long page is measured by its width."""
    w, h = page.rect.width, page.rect.height
    return 1060 / w if h > 2 * w else 1500 / max(w, h)


HEB, LAT = (pymupdf.Font(fontfile=f"C:/Windows/Fonts/{f}.ttf") for f in ("david", "times"))
OPEN, CLOSE = "([{", ")]}"
SIGNS = "\u200e\u200f\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069"


def words(text):
    """A comment as words; a word = [(character, level)], level 1 = subscript, 2 = power. None = new line. A formula is one word."""
    for a, b in (("\u202d", "\x01"), ("\u202c", "\x02")):
        text = text.replace(a, b)
    text = re.sub(r"<span[^>]*>", "\x01", text).replace("</span>", "\x02")
    out, word, level, inside = [], [], 0, False
    for part in re.findall(r"<[a-z/][^>]*>|&\w+;|.", text, re.S):
        c = unescape(part)
        if part.startswith("<br"):
            out += [word, None]
            word = []
        elif len(part) > 1 and part[0] == "<":
            level = {"<sub>": 1, "<sup>": 2}.get(part, 0)
        elif c in "\x01\x02":
            inside = c == "\x01"
        elif c in SIGNS:
            continue
        elif c == "\xa0" or c.isspace() and inside:
            word.append((" ", 0))
        elif c.isspace():
            out.append(word)
            word = []
        else:
            word.append((c, level))
    merged = []
    for w in out + [word]:
        last = merged[-1] if merged else None
        if w == []:
            continue
        if w and last and not any(hebrew(c) for c, _ in w + last) and last[-1][0] not in ",.:;?!":
            last += [(" ", 0)] + w  # 450 [m], a = 4: one formula also without a span
        else:
            merged.append(w)
    return merged


def hebrew(c):
    return "\u0590" <= c <= "\u05ff"


def visual(word):
    """The characters of one word from left to right: Hebrew reversed, a formula inside it kept in its own direction."""
    n, runs, i = len(word), [], 0
    while i < n:
        c = word[i][0]
        sign = c in "-+" and i + 1 < n and word[i + 1][0].isalnum() and not hebrew(word[i + 1][0]) and (i == 0 or word[i - 1][0] in OPEN)
        if hebrew(c) or not (c.isalnum() or c in OPEN + "√Δ|°" or sign):
            runs.append([word[i]])
            i += 1
            continue
        j = i
        while j < n and not hebrew(word[j][0]):
            j += 1
        while j > i + 1 and (word[j - 1][0] in ",.:;?!- \"'" or word[j - 1][0] in OPEN + CLOSE and unbalanced(word[i:j])):
            j -= 1
        if unbalanced(word[i:j]):  # a bracket that belongs to the Hebrew sentence
            j = i + 1
        runs.append(word[i:j])
        i = j
    mirror = dict(zip("()[]{}", ")(][}{"))
    return [(mirror.get(r[0][0], r[0][0]), r[0][1]) if len(r) == 1 else q for r in reversed(runs) for q in r]


ARROWS = dict(zip("⇒→⟹⟶", "⇐←⟸⟵"))


def leftward(text):
    """An arrow between the words of a Hebrew comment points left, the way the comment is read (her rule, 2026-12-26).
    An arrow inside a formula (<span>), or with no Hebrew beside it, keeps its direction."""
    parts = re.split(r"(<span.*?</span>)", text, flags=re.S)
    for k in range(0, len(parts), 2):
        s = parts[k]
        parts[k] = re.sub("[" + "".join(ARROWS) + "]", lambda m: ARROWS[m[0]] if any(hebrew(c) for c in s[:m.start()].rstrip()[-1:] + s[m.end():].lstrip()[:1]) else m[0], s)
    return "".join(parts)


def unbalanced(w):
    t = "".join(c for c, _ in w)
    return any(t.count(a) != t.count(b) for a, b in zip(OPEN, CLOSE))


def paper(pix, box):
    """How light the paper is under a box, 0 to 255."""
    x0, y0, x1, y1 = [int(v) for v in box]
    v = sorted(b"".join(pix.samples[y * pix.stride + max(x0, 0):y * pix.stride + min(x1, pix.width)] for y in range(max(y0, 0), min(y1, pix.height), 3)))
    return v[len(v) // 2] if v else 255


def rough(page, box):
    """Share of the area under a comment that is clearly darker than its paper: bold grid, erased writing. A dark photo counts as 1."""
    p = page.get_pixmap(matrix=pymupdf.Matrix(1.5, 1.5), clip=box & page.rect, colorspace="gray")
    if p.width < 3 or p.height < 3:
        return 0
    v = sorted(b"".join(p.samples[y * p.stride:y * p.stride + p.width] for y in range(p.height)))
    light = v[len(v) * 4 // 5]
    return 1 if light < 185 else sum(1 for q in v if q < light - 30) / len(v)


ROUGH, LINES = .12, .02  # a small correction / a comment gets a light background above this: LINES = already when ruled lines run through it.
# On clean paper never (Marianna, 2026-12-27)


def html(page, box, text, size, dim=False):
    """Writes a comment, right to left. The order of the characters is set here, so a formula can never come out reversed."""
    def look(c, level, s):
        f = HEB if hebrew(c) or c in " .,:;?!-\"'" else LAT
        k = s * (.68 if level else 1)
        return f, k, f.text_length(c, k)

    ws, first = words(leftward(text)), size
    while True:
        lines, x = [[]], 0
        for w in ws:
            if w is None:
                lines.append([])
                x = 0
                continue
            v = visual(w)
            wide = sum(look(*q, size)[2] for q in v)
            if x and x + wide > box.width:
                lines.append([])
                x = 0
            lines[-1].append((v, wide))
            x += wide + .25 * size
        widest = max(wide for line in lines for _, wide in line)
        if len(lines) * 1.12 * size <= box.height + .2 * size and widest <= box.width or size < .5 * first:
            break
        size *= .96
    if size < .8 * first:
        print("small text", round(size / first, 2), text[:40])
    wide = max(sum(w + .25 * size for _, w in line) for line in lines)
    under = rough(page, pymupdf.Rect(box.x1 - wide, box.y0, box.x1, box.y0 + len(lines) * 1.12 * size))  # only where the words are
    if dim or under == 1 or under > LINES and any(hebrew(c) for c in text):  # a dark photo, lines, bold grid or erased writing: a light strip behind the comment, or the red cannot be read
        for i, line in enumerate(lines):
            wide = sum(w + .25 * size for _, w in line)
            page.draw_rect(pymupdf.Rect(box.x1 - wide, box.y0 + i * 1.12 * size, box.x1 + .15 * size, box.y0 + (i + 1.12) * 1.12 * size), color=None, fill=(1, 1, 1), fill_opacity=.8)
    ink = pymupdf.TextWriter(page.rect)
    for i, line in enumerate(lines):
        x, y = box.x1, box.y0 + (.85 + i * 1.12) * size
        for v, wide in line:
            x -= wide
            at = x
            for c, level in v:
                f, k, step = look(c, level, size)
                ink.append((at, y + (.18 * size if level == 1 else -.35 * size if level == 2 else 0)), c, font=f, fontsize=k)
                at += step
            x -= .25 * size
    ink.write_text(page, color=RED)


def written(x, y, text, size):
    """The box a small correction takes."""
    w = sum((HEB if hebrew(c) else LAT).text_length(c, size * (.68 if level else 1)) for c, level in words(f"<span>{text}</span>")[0])
    up, down = (.86, -.3) if text.startswith("<sup>") else (.72, .1)
    return pymupdf.Rect(x - .08 * size, y - up * size, x + w + .08 * size, y + down * size)


def write(page, x, y, text, size):
    box = written(x, y, text, size)
    if rough(page, box) > ROUGH:
        page.draw_rect(box, color=None, fill=(1, 1, 1), fill_opacity=.75)
    ink = pymupdf.TextWriter(page.rect)
    for c, level in words(f"<span>{text}</span>")[0]:
        f, k = HEB if hebrew(c) else LAT, size * (.68 if level else 1)
        ink.append((x, y + (.18 * size if level == 1 else -.35 * size if level == 2 else 0)), c, font=f, fontsize=k)
        x += f.text_length(c, k)
    ink.write_text(page, color=RED)


def wording(n, items):
    """Her rules on comments (2026-12-26) that a program can see."""
    if not [i for i in items if i[0] != "margin"]:
        print(f"page {n}: no mark at all; a page with a solution needs a tick, a page without one needs [\"blank\"]")
    for t in (i[5] for i in items if i[0] == "text"):
        if re.match(r"\d?[א-ו](, ?[א-ו]|-[א-ו])*[.:] ", t):
            print(f"page {n}: part letter before a comment; a local comment has none, one on a whole part says 'בסעיף ג'", t[:40])
        if "נגרר" in t and re.search(r"צריך|נכונה|מקבלים", t):
            print(f"page {n}: only 'נגרר', without the right value", t[:40])
        if re.search(r"צומת|נקודת ה?(קשר|חיבור)\b", t):
            print(f"page {n}: say 'נקודת הקשירה'", t[:40])


def score(page, x, y, text, size):
    ink = pymupdf.TextWriter(page.rect)
    ink.append((x, y + .85 * size), text, font=pymupdf.Font(fontfile="C:/Windows/Fonts/davidbd.ttf"), fontsize=size)
    ink.write_text(page, color=RED)


def filled(x0, y0, x1, y1, text):
    """The part of a comment's box that its words take, about; the words start at the right."""
    long = len(re.sub("<[^>]*>", "", text)) * 11
    lines = max(1, -(-long // max(x1 - x0, 1)) + text.count("<br"))
    return max(x0, x1 - long) if lines == 1 else x0, y0, x1, min(y1, y0 + 31 * lines)


def apart(p, q):
    return ((max(q[0] - p[2], p[0] - q[2], 0)) ** 2 + (max(q[1] - p[3], p[1] - q[3], 0)) ** 2) ** .5


def circles(n, items):
    """A deduction circle stands right beside the comment that explains it, not beside the answer (Marianna, 2026-12-27, rule 57)."""
    notes = [filled(*a[:5]) for k, *a in items if k == "text"]
    for a in (a for k, *a in items if k == "minus"):
        gap = min((apart((a[0] - 26, a[1] - 26, a[0] + 26, a[1] + 26), q) for q in notes), default=None)
        if gap is None:
            print(f"page {n}: deduction {a[2]} at {a[0]:.0f},{a[1]:.0f} has no comment on its page")
        elif gap > 100:
            print(f"page {n}: deduction {a[2]} at {a[0]:.0f},{a[1]:.0f} is {gap:.0f} away from the nearest comment; put it beside the comment that explains it")


def away(box, items):
    """Pixels from a comment to the nearest mark on its page: her rule 57, a comment stands right beside the place it is about."""
    box = filled(*box)
    spots = {"minus": lambda a: (a[0] - 26, a[1] - 26, a[0] + 26, a[1] + 26), "ok": lambda a: (a[0], a[1] - 26, a[0] + 40, a[1] + 16),
             "write": lambda a: (a[0], a[1] - 25, a[0] + 40, a[1]), "brace": lambda a: (a[0] - 12, a[1], a[0], a[2]),
             "missing": lambda a: (min(a[0], a[3]) - 17, min(a[1], a[4]) - 17, max(a[0], a[3]) + 17, max(a[1], a[4]) + 17)}
    spots["half"] = spots["ok"]
    spots["ring"] = spots["cross"] = spots["sign"] = lambda a: (min(a[0], a[2]), min(a[1], a[3]), max(a[0], a[2]), max(a[1], a[3]))
    gaps = [apart(box, q) for q in (spots[k](a) for k, *a in items if k in spots)]
    return min(gaps, default=None)


def dark(pix, box):
    """Part of a box that is covered by writing (darker than the paper round it)."""
    x0, y0, x1, y1 = [int(v) for v in box]
    rows = [pix.samples[y * pix.stride + max(x0, 0):y * pix.stride + min(x1, pix.width)] for y in range(max(y0, 0), min(y1, pix.height), 2)]
    v = sorted(b"".join(rows))
    return sum(1 for q in v if q < v[len(v) * 3 // 4] - 70) / len(v) if v else 0


def plain(page):
    """A page with nothing on it at all: one shade of grey, no text, no notes. A scan of an empty sheet is not plain: look at it, then "empty"."""
    if page.get_text().strip() or any(True for _ in page.annots()):
        return False
    s = page.get_pixmap(dpi=100, colorspace="gray").samples
    return max(s) - min(s) <= 3


def empty_pages(d, marks):
    """The pages that are left out of the checked file (rule 64); when all are empty, none."""
    bare = [n for n in range(1, len(d) + 1) if ["empty"] in marks.get(n, []) or marks.get(n, []) in ([], [["blank"]]) and plain(d[n - 1])]
    return [] if len(bare) == len(d) else bare


def cover(c, scores):
    """A ruled table, question number and score only, everything centred in its cell (her rules, 2026-12-26). Returns the final grade.
    A cancelled question: score x weight = points, rounded UP to a whole number, because the site takes whole numbers only;
    the final grade is the sum of the rounded points (Marianna, 2026-12-27, rule 61)."""
    bold = pymupdf.Font(fontfile="C:/Windows/Fonts/davidbd.ttf")
    wide, h, right, top, size = (130, 130), 34, 535, 60, 18
    live = [s for _, s in scores if s != "X"]
    total = sum(live)
    rows = [(str(q), str(s)) for q, s in scores]
    if len(live) < len(scores):
        if not live or 100 % len(live):
            raise SystemExit(f"{len(live)} questions left: a full score is not a whole number of points; ask her how to weigh them")
        exact = lambda v: f"{v:.2f}".rstrip("0").rstrip(".")
        weight, full = 5 / len(live), 100 // len(live)
        up = lambda s: -(-5 * s // len(live))
        total = sum(up(s) for s in live)
        rows = [(str(q), "בוטלה" if s == "X" else f"{s} × {exact(weight)} = {exact(s * weight)}" + (f" → {up(s)}" if up(s) * len(live) != 5 * s else "")) for q, s in scores]
        rows.append(("ציון סופי", str(total)))
        gone = ", ".join(str(q) for q, s in scores if s == "X")
        one = "," not in gone
        wide, right = (105, 215), 550
        note = (f"{'שאלה' if one else 'שאלות'} {gone} {'בוטלה' if one else 'בוטלו'}, לכן כל אחת מ-{len(live)} השאלות האחרות שווה {full} נקודות במקום 20. "
                f"הציון של כל שאלה: הנקודות שקיבלת מתוך 20, כפול {exact(weight)}, מעוגל כלפי מעלה למספר שלם.")
        html(c, pymupdf.Rect(30, top + 4, right - sum(wide) - 15, top + 230), note, 14)
    ink = pymupdf.TextWriter(c.rect)
    for r, row in enumerate([("מספר שאלה", "ציון")] + rows):
        x1 = right
        for w, t in zip(wide, row):
            cell = pymupdf.Rect(x1 - w, top + r * h, x1, top + (r + 1) * h)
            x1 -= w
            c.draw_rect(cell, color=RED, width=1)
            shown = t[::-1] if hebrew(t[0]) else t  # Hebrew is written left to right here
            fonts = [bold if bold.has_glyph(ord(ch)) else LAT for ch in shown]
            x = cell.x0 + (w - sum(f.text_length(ch, size) for f, ch in zip(fonts, shown))) / 2
            for f, ch in zip(fonts, shown):
                ink.append((x, cell.y0 + h / 2 + size * .33), ch, font=f, fontsize=size)
                x += f.text_length(ch, size)
    ink.write_text(c, color=RED)
    return total


def mark(source, out, scores, marks, hide=None, order=None):
    d = pymupdf.open(source)
    if hide:
        flat = pymupdf.open()
        for i, p in enumerate(d, 1):
            z = scale(p)
            if i == hide[0]:
                p.draw_rect(pymupdf.Rect(*[v / z for v in hide[1:]]), color=(1, 1, 1), fill=(1, 1, 1))
            q = flat.new_page(width=p.rect.width, height=p.rect.height)
            q.insert_image(q.rect, stream=p.get_pixmap(matrix=pymupdf.Matrix(1.6 * z, 1.6 * z)).tobytes("jpeg"))
        d = flat
    bare = empty_pages(d, marks)
    for n in bare:
        if [i for i in marks.get(n, []) if i[0] not in ("empty", "blank")]:
            raise SystemExit(f"page {n} is called empty and has marks")
    if bare:
        print("empty pages left out:", *bare)
    for n in (n for n in range(1, len(d) + 1) if n not in bare):
        wording(n, marks.get(n, []))
        circles(n, marks.get(n, []))
    for n, items in marks.items():
        p = d[n - 1]
        z = scale(p)
        p.remove_rotation()
        before = p.get_pixmap(matrix=pymupdf.Matrix(z, z), colorspace="gray")
        p.wrap_contents()
        for kind, *a in items:
            if kind == "margin":
                b = p.mediabox
                p.set_mediabox(pymupdf.Rect(b.x0, b.y0, b.x1 + a[0] / z, b.y1))
        for kind, *a in items:
            if kind == "text":
                covered = dark(before, a[:4])
                if covered > .02:
                    print(f"page {n}: covers writing ({covered:.0%})", a[4][:40])
                gap = away(a[:5], items)
                if gap is not None and gap > 70:
                    print(f"page {n}: nearest mark is {gap:.0f} away; look that it stands right beside its place", a[4][:40])
            small = {"write": lambda: [v * z for v in written(a[0] / z, a[1] / z, a[2], 30 / z)], "score": lambda: [a[0] + 25, a[1], a[0] + 95, a[1] + 38],
                     "minus": lambda: [a[0] - 26, a[1] - 26, a[0] + 26, a[1] + 26]}.get(kind)
            if small and dark(before, small()) > .06:  # her rule 57: nothing of ours on the student's writing
                print(f"page {n}: {kind} at {a[0]:.0f},{a[1]:.0f} covers writing ({dark(before, small()):.0%})")
            if kind in ("ok", "half"):
                x, y = a[0] / z, a[1] / z
                p.draw_polyline([(x, y), (x + 10 / z, y + 16 / z), (x + 40 / z, y - 26 / z)], color=RED, width=4 / z)
                if kind == "half":
                    p.draw_line((x + 16 / z, y - 13 / z), (x + 36 / z, y + 1 / z), color=RED, width=3 / z)
            elif kind == "write":
                write(p, a[0] / z, a[1] / z, a[2], 30 / z)
            elif kind == "cross":
                p.draw_line((a[0] / z, a[1] / z), (a[2] / z, a[3] / z), color=RED, width=3 / z)
            elif kind == "ring":  # around a wrong sign or value, [x0, y0, x1, y1]; the right line is written beside it
                p.draw_oval(pymupdf.Rect(*[v / z for v in a[:4]]), color=RED, width=2.5 / z)
            elif kind == "sign":  # [x0, y0, x1, y1, right sign]: a circle on the wrong sign and the right one above it (her rule 49)
                r = pymupdf.Rect(*[v / z for v in a[:4]])
                p.draw_oval(r, color=RED, width=2.5 / z)
                x, y, k, w = (r.x0 + r.x1) / 2, r.y0 - 14 / z, 10 / z, 3.5 / z
                p.draw_line((x - k, y), (x + k, y), color=RED, width=w)
                if a[4] == "+":
                    p.draw_line((x, y - k), (x, y + k), color=RED, width=w)
            elif kind == "missing":  # [x, y, sign, x1, y1]: a sign the student left out, in a circle, with an arrow to its place (her rule 49)
                x, y, k, w, r = a[0] / z, a[1] / z, 9 / z, 3.5 / z, 17 / z
                p.draw_circle((x, y), r, color=RED, width=2.5 / z)
                p.draw_line((x - k, y), (x + k, y), color=RED, width=w)
                if a[2] == "+":
                    p.draw_line((x, y - k), (x, y + k), color=RED, width=w)
                end = pymupdf.Point(a[3] / z, a[4] / z)
                u = (end - pymupdf.Point(x, y)).unit
                p.draw_line(pymupdf.Point(x, y) + u * r, end, color=RED, width=2.5 / z)
                for s in (1, -1):
                    p.draw_line(end, end - u * (9 / z) + pymupdf.Point(-u.y, u.x) * (s * 6 / z), color=RED, width=2.5 / z)
            elif kind == "brace":
                x, y0, y1 = [v / z for v in a[:3]]
                p.draw_polyline([(x - 12 / z, y0), (x, y0), (x, y1), (x - 12 / z, y1)], color=RED, width=2.5 / z)
            elif kind == "score":
                score(p, (a[0] + 25) / z, a[1] / z, a[2], 38 / z)
            elif kind == "minus":
                on_dark = paper(before, [a[0] - 26, a[1] - 26, a[0] + 26, a[1] + 26]) < 185  # a dark photo: white inside the circle
                p.draw_circle((a[0] / z, a[1] / z), 26 / z, color=RED, fill=(1, 1, 1) if on_dark else None, width=3 / z)
                p.insert_text(((a[0] - 17) / z, (a[1] + (11 if a[2] < 10 else 8)) / z), f"-{a[2]}", fontsize=(32 if a[2] < 10 else 23) / z, color=RED)
            elif kind == "text":
                html(p, pymupdf.Rect(*[v / z for v in a[:4]]), a[4], 25 / z, paper(before, a[:4]) < 150)
    if not scores and bare:
        d.select([i for i in range(len(d)) if i + 1 not in bare])
    if not scores:  # a further file of a student who handed in several: the cover is on the first one
        tidy(a4(d)).save(out, garbage=1, deflate=True)  # one size for all pages, no attachment panel
        return 0
    total = cover(d.new_page(0, width=595, height=842), scores)
    if order:  # the student's pages in question order, behind the cover; pages are only moved, never dropped
        if sorted(order) != list(range(1, len(d))):
            raise SystemExit(f"order must name each of the {len(d) - 1} pages once")
    if order or bare:
        d.select([0] + [n for n in order or range(1, len(d)) if n not in bare])
    tidy(a4(d)).save(out, garbage=1, deflate=True)  # one size for all pages, no attachment panel
    return total


if __name__ == "__main__":
    spec = json.load(open(sys.argv[2], encoding="utf-8"))
    print("total", mark(sys.argv[1], sys.argv[3], list(spec["scores"].items()), {int(k): v for k, v in spec["pages"].items()}, order=spec.get("order")))
