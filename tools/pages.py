"""Pictures of a submission's pages, with a ruler for placing marks (the positions `mark.py` uses).

pages.py SUBMISSION.pdf OUT_PREFIX [--zoom PAGE x0 y0 x1 y1]      writes PREFIX_p1.png ...; --zoom writes one enlarged part, PREFIX_zoom.png
"""
import io
import sys

import pymupdf
from PIL import Image, ImageDraw

from mark import scale


def picture(page, k=1, clip=None):
    z = scale(page) * k
    x = page.get_pixmap(matrix=pymupdf.Matrix(z, z), clip=clip)
    return Image.open(io.BytesIO(x.tobytes("png"))).convert("RGB")


def ruled(im):
    """Adds a scale at the top and at the left, outside the page: a number every 100."""
    s = Image.new("RGB", (im.width + 40, im.height + 22), "white")
    s.paste(im, (40, 22))
    d = ImageDraw.Draw(s)
    for v in range(0, im.width, 100):
        d.text((40 + v, 4), str(v), fill="blue")
        d.line((40 + v, 16, 40 + v, 22), fill="blue")
    for v in range(0, im.height, 100):
        d.text((4, 16 + v), str(v), fill="blue")
        d.line((32, 22 + v, 40, 22 + v), fill="blue")
    return s


if __name__ == "__main__":
    doc, out = pymupdf.open(sys.argv[1]), sys.argv[2]
    if "--zoom" in sys.argv:
        n, *box = [float(v) for v in sys.argv[sys.argv.index("--zoom") + 1:]]
        page = doc[int(n) - 1]
        z = scale(page)
        picture(page, 2.5, pymupdf.Rect(*[v / z for v in box])).save(out + "_zoom.png")
    else:
        for i, page in enumerate(doc, 1):
            im = picture(page)
            for k in range(0, im.height, 1600):  # a very long page is cut into parts; the ruler of a part starts at its top
                ruled(im.crop((0, k, im.width, min(k + 1600, im.height)))).save(f"{out}_p{i}{f'_from{k}' if k else ''}.png")
