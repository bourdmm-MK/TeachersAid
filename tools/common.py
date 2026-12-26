"""Shared by all tools: settings, the index of checked files, page pictures."""
import csv
import io
import json
import os
import warnings

warnings.filterwarnings("ignore")
import pymupdf
from PIL import Image

pymupdf.TOOLS.mupdf_display_errors(False)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = json.load(open(os.path.join(ROOT, "config.local.json"), encoding="utf-8"))
INDEX = os.path.join(CFG["knowledge"], "_index", "index.csv")


def work(*p):
    d = os.path.join(CFG["work"], *p[:-1])
    os.makedirs(d, exist_ok=True)
    return os.path.join(d, p[-1])


def index():
    return {r["code"]: r for r in csv.DictReader(open(INDEX, encoding="utf-8-sig"))}


def source(row):
    return os.path.join(CFG["sources"], row["path"])


def picture(page, width=850, max_height=1500, clip=None):
    z = min(width / page.rect.width, max_height / page.rect.height)
    x = page.get_pixmap(matrix=pymupdf.Matrix(z, z), clip=clip)
    return Image.open(io.BytesIO(x.tobytes("png"))).convert("RGB")


def side_by_side(ims):
    s = Image.new("RGB", (sum(i.width for i in ims), max(i.height for i in ims)), "white")
    x = 0
    for i in ims:
        s.paste(i, (x, 0))
        x += i.width
    return s


def sheets(pdf, name, per=3):
    """All pages of a PDF as pictures of `per` pages; returns the file names."""
    d, out = pymupdf.open(pdf), []
    for i in range(0, len(d), per):
        o = work("pages", f"{name}_{i // per + 1}.jpg")
        side_by_side([picture(d[k]) for k in range(i, min(i + per, len(d)))]).save(o, quality=85)
        out.append(o)
    return out
