"""Cut out the area round every deduction she circled in blue: the fastest way to learn from a pile of checked files.

    deductions.py COURSE_SEMESTER_MAMAN     e.g. yesodot-mugbar_2025c_13   ->  work/crops/..., 12 cuttings in a picture

Held-out files are skipped. Now and then a cutting shows a student's own blue marker.
"""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from common import index, picture, pymupdf, source, work

W, H = 640, 400


def corners(item):
    for x in item[1:]:
        if isinstance(x, pymupdf.Point):
            yield x
        elif isinstance(x, pymupdf.Rect):
            yield from (x.tl, x.br)
        elif isinstance(x, pymupdf.Quad):
            yield from (x.ul, x.lr)


def circles(page):
    u, found = page.rect.width / 612, []
    for g in page.get_drawings():
        f = g.get("fill")
        if not f or len(f) != 3 or not (f[0] < .1 and .38 < f[1] < .5 and f[2] > .95):
            continue
        for item in g["items"]:
            p = list(corners(item))
            if not p:
                continue
            q = [min(a.x for a in p), min(a.y for a in p), max(a.x for a in p), max(a.y for a in p)]
            for c in [c for c in found if q[0] < c[2] + 4 * u and q[2] > c[0] - 4 * u and q[1] < c[3] + 4 * u and q[3] > c[1] - 4 * u]:
                found.remove(c)
                q = [min(q[0], c[0]), min(q[1], c[1]), max(q[2], c[2]), max(q[3], c[3])]
            found.append(q)
    return [c for c in found if 6 * u < c[2] - c[0] < 120 * u and c[3] - c[1] > 6 * u]


def main(group):
    font, cuts = ImageFont.truetype("arial.ttf", 16), []
    for code, r in index().items():
        if not code.startswith(group + "_") or r["holdout"] == "1":
            continue
        for p in pymupdf.open(source(r)):
            z = 900 / p.rect.width
            hw, hh = W / 2 / z, (H - 22) / 2 / z
            for c in circles(p):
                x = min(max(0, (c[0] + c[2]) / 2 - hw), max(0, p.rect.width - 2 * hw))
                y = min(max(0, (c[1] + c[3]) / 2 - hh * 1.2), max(0, p.rect.height - 2 * hh))
                im = picture(p, 900, 1e9, pymupdf.Rect(x, y, x + 2 * hw, y + 2 * hh))
                a = np.asarray(im).astype(int)
                if ((a[..., 0] > 170) & (a[..., 1] < 130) & (a[..., 2] < 130)).sum() < 25:
                    continue
                k = Image.new("RGB", (W, H), "#ccc")
                k.paste(im, (0, 22))
                ImageDraw.Draw(k).text((4, 2), f"{code} p{p.number + 1}", fill="blue", font=font)
                cuts.append(k)
    for i in range(0, len(cuts), 12):
        part = cuts[i:i + 12]
        s = Image.new("RGB", (W * 4 + 12, (H + 4) * ((len(part) + 3) // 4)), "white")
        for j, k in enumerate(part):
            s.paste(k, ((W + 4) * (j % 4), (H + 4) * (j // 4)))
        o = work("crops", f"{group}_{i // 12 + 1:02d}.jpg")
        s.save(o, quality=82)
        print(o)
    print("deductions:", len(cuts))


if __name__ == "__main__":
    main(sys.argv[1])
