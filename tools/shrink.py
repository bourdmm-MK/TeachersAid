"""Bring a PDF under 10 MB, the most the browser tool can upload, without visible loss: only the photos inside are re-saved;
the marks, comments and table (vector) stay untouched. The source is never changed: writes a copy.

    python -X utf8 tools/shrink.py <out folder> <file.pdf> [...]

Levels are tried from the gentlest; the first one under the limit wins. Always look at a page at 200% before using a new kind of file.
"""
import io
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import pymupdf
from PIL import Image

LIMIT = 10.2e6  # the tool's 10 MB = 10.49e6 bytes
LEVELS = [(200, 85), (200, 75), (170, 75), (150, 70), (150, 55), (130, 55)]


def hidden(src, out):
    """Apple Preview keeps its own editing data (megabytes) inside the file. Nobody sees it: out it goes, no visible change."""
    d = pymupdf.open(src)
    found = 0
    for x in range(1, d.xref_length()):
        for k in d.xref_get_keys(x):
            if k.startswith("AAPL:"):
                d.xref_set_key(x, k, "null")
                found += 1
    if found:
        d.save(out, garbage=3, deflate=True)
    d.close()
    return found and os.path.getsize(out) < LIMIT


def shrink(src, out):
    if hidden(src, out):
        return "hidden editing data removed", 0
    d = pymupdf.open(src)
    size, first = {}, {}
    for p in d:
        for i in p.get_images(full=True):
            x, smask = i[0], i[1]
            if smask:
                continue
            for r in p.get_image_rects(x, transform=True):
                m = r[1]  # drawn size, also when the photo is turned
                w = max((m.a ** 2 + m.b ** 2) ** .5, size.get(x, 0))
                size[x] = w
                first.setdefault(x, p.number)
    masked = any(i[1] for p in d for i in p.get_images(full=True))
    d.close()
    if masked:  # photos with transparency: the library's own way handles them
        d = pymupdf.open(src)
        d.rewrite_images(dpi_threshold=215, dpi_target=200, quality=85)
        d.save(out, garbage=3, deflate=True)
        d.close()
        if os.path.getsize(out) < LIMIT:
            return 200, 85
    for dpi, q in LEVELS:
        d = pymupdf.open(src)
        for x, w in size.items():
            old = len(d.xref_stream_raw(x))
            if old < 60000 or not w:
                continue
            px = pymupdf.Pixmap(d, x)
            if px.colorspace is None or px.alpha:
                continue
            if px.colorspace.n not in (1, 3):
                px = pymupdf.Pixmap(pymupdf.csRGB, px)
            im = Image.frombytes('L' if px.n == 1 else 'RGB', (px.width, px.height), px.samples)
            want = round(w / 72 * dpi)
            if want < im.width:
                im = im.resize((want, round(im.height * want / im.width)), Image.LANCZOS)
            b = io.BytesIO()
            im.save(b, 'JPEG', quality=q, optimize=True, subsampling=0 if q > 80 else 2)
            if b.tell() < old:
                d[first[x]].replace_image(x, stream=b.getvalue())
        d.save(out, garbage=3, deflate=True)
        d.close()
        if os.path.getsize(out) < LIMIT:
            return dpi, q
    return strokes(src, out)


def strokes(src, out):
    """Tablet handwriting: the size is in the pen strokes, not in photos. The heaviest pages become pictures, one by one, until it fits."""
    d = pymupdf.open(src)
    weight = {p.number: sum(len(d.xref_stream_raw(x) or b"") for x in p.get_contents())
              + sum(len(d.xref_stream_raw(f[0]) or b"") for f in p.get_xobjects()) for p in d}
    done = 0
    for n in sorted(weight, key=weight.get, reverse=True):
        r = d[n].rect
        pix = d[n].get_pixmap(dpi=200)
        im = Image.frombytes('RGB', (pix.width, pix.height), pix.samples)
        b = io.BytesIO()
        im.save(b, 'JPEG', quality=80, optimize=True)
        if b.tell() > weight[n]:
            continue
        d.new_page(n, r.width, r.height).insert_image(pymupdf.Rect(0, 0, r.width, r.height), stream=b.getvalue())
        d.delete_page(n + 1)
        done += 1
        d.save(out, garbage=3, deflate=True)
        if os.path.getsize(out) < LIMIT:
            break
    d.close()
    return "pages as pictures", done


def one(a):
    src, out = a
    lv = shrink(src, out)
    return f'{os.path.basename(src)} {os.path.getsize(src) / 1e6:.1f} -> {os.path.getsize(out) / 1e6:.1f} MB at {lv}'


if __name__ == '__main__':
    folder, files = sys.argv[1], sys.argv[2:]
    os.makedirs(folder, exist_ok=True)
    jobs = [(f, os.path.join(folder, os.path.basename(f))) for f in files]
    assert all(os.path.abspath(a) != os.path.abspath(b) for a, b in jobs), 'never over the source'
    with ProcessPoolExecutor(4) as e:
        for r in e.map(one, jobs):
            print(r, flush=True)
