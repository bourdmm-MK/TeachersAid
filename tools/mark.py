"""Writes a proposed check on a copy of a submission: a cover with the scores, and red marks and comments on the pages.

mark.py SUBMISSION.pdf CHECK.json OUT.pdf        a warning is printed for a comment that covers writing or does not fit
CHECK.json: {"scores": {"1": 18, ...}, "pages": {"1": [["margin", 260], ["score", x, y, "18/20"], ["ok", x, y], ["minus", x, y, 2],
             ["text", x0, y0, x1, y1, "Hebrew, <sub> allowed"]]}}
Positions are pixels of the pictures made by `pages.py`. "margin" adds an empty strip of that width on the right of the page (x from the
page's width on), for a page with no free space. "scores": {} = no cover (a further file of the same student).
Scores and circled deductions must agree: every score is the maximum less its circles.
"""
import json
import sys

import pymupdf

RED = (.8, .05, .1)
CSS = "* {font-family: David; color: #c8102e; font-size: %spx; direction: rtl; text-align: right; line-height: 1.1}"
FONTS = pymupdf.Archive("C:/Windows/Fonts")
FACE = "@font-face {font-family: David; src: url(david.ttf);} @font-face {font-family: David; font-weight: bold; src: url(davidbd.ttf);}"


def scale(page):
    """Pixels of the pictures per PDF point: the long side is 1500; a very long page is measured by its width."""
    w, h = page.rect.width, page.rect.height
    return 1060 / w if h > 2 * w else 1500 / max(w, h)


def html(page, box, text, size):
    spare, scale = page.insert_htmlbox(box, f'<div dir="rtl">{text}</div>', css=FACE + CSS % size, archive=FONTS)
    if scale < .8:
        print("small text", round(scale, 2), text[:40])


def dark(pix, box):
    """Part of a box that is covered by writing (darker than the paper round it)."""
    x0, y0, x1, y1 = [int(v) for v in box]
    rows = [pix.samples[y * pix.stride + max(x0, 0):y * pix.stride + min(x1, pix.width)] for y in range(max(y0, 0), min(y1, pix.height), 2)]
    v = sorted(b"".join(rows))
    return sum(1 for q in v if q < v[len(v) * 3 // 4] - 70) / len(v) if v else 0


def mark(source, out, scores, marks, hide=None):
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
            if kind == "ok":
                x, y = a[0] / z, a[1] / z
                p.draw_polyline([(x, y), (x + 10 / z, y + 16 / z), (x + 40 / z, y - 26 / z)], color=RED, width=4 / z)
            elif kind == "score":
                html(p, pymupdf.Rect(a[0] / z, a[1] / z, (a[0] + 130) / z, (a[1] + 55) / z), f"<b>{a[2]}</b>", 38 / z)
            elif kind == "minus":
                p.draw_circle((a[0] / z, a[1] / z), 26 / z, color=RED, width=3 / z)
                p.insert_text(((a[0] - 17) / z, (a[1] + 11) / z), f"-{a[2]}", fontsize=32 / z, color=RED)
            elif kind == "text":
                html(p, pymupdf.Rect(*[v / z for v in a[:4]]), a[4], 25 / z)
    if not scores:  # a further file of a student who handed in several: the cover is on the first one
        d.save(out, garbage=4, deflate=True)
        return 0
    # cover: a ruled table, question number and score only, everything centred in its cell (her rules, 2026-12-26)
    c = d.new_page(0, width=595, height=842)
    bold = pymupdf.Font(fontfile="C:/Windows/Fonts/davidbd.ttf")
    w, h, right, top, size = 130, 34, 535, 60, 18
    ink = pymupdf.TextWriter(c.rect)
    for r, row in enumerate([("מספר שאלה", "ציון")] + [(str(q), str(s)) for q, s in scores]):
        for k, t in enumerate(row):
            cell = pymupdf.Rect(right - (k + 1) * w, top + r * h, right - k * w, top + (r + 1) * h)
            c.draw_rect(cell, color=RED, width=1)
            shown = t if t.isdigit() else t[::-1]  # Hebrew is written left to right here
            ink.append((cell.x0 + (w - bold.text_length(shown, size)) / 2, cell.y0 + h / 2 + size * .33), shown, font=bold, fontsize=size)
    ink.write_text(c, color=RED)
    d.save(out, garbage=4, deflate=True)
    return sum(s for _, s in scores)


if __name__ == "__main__":
    spec = json.load(open(sys.argv[2], encoding="utf-8"))
    print("total", mark(sys.argv[1], sys.argv[3], list(spec["scores"].items()), {int(k): v for k, v in spec["pages"].items()}))
