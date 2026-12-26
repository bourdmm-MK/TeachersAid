"""Remove the teacher's marks from a checked PDF, to get back what the student handed in (for blind tests).

    strip_ink.py checked.pdf clean.pdf

The marks made on the iPad are vector ink in fixed colours (red pen, blue circles), so their "fill" command is turned
into "draw nothing". Marks added as PDF annotations are deleted. The result is
saved as pictures only, because the iPad also stores hidden text of what it read in the handwriting, her scores included. A student who used the very same red loses it too:
compare the two files when a page looks incomplete.
"""
import re
import sys
import warnings

warnings.filterwarnings("ignore")
import pymupdf

INK = [(0.929, 0.212, 0.141), (0.0, 0.435, 1.0),  # iPad Markup: red, blue
       (0.898, 0.133, 0.216), (0.898, 0.129, 0.212)]  # red typed on a computer (2024a)
TOKEN = re.compile(rb"\((?:\\.|[^\\()])*\)|<[0-9A-Fa-f\s]*>|/[^\s/\[\]()<>]+|[\d.+-]+|[A-Za-z'\"*]+[01*]?")
COLOUR = {b"sc", b"scn", b"rg", b"g", b"k"}
PAINT = {b"f", b"F", b"f*", b"B", b"B*", b"b", b"b*", b"S", b"s", b"Tj", b"TJ"}


def is_ink(nums):
    try:
        c = [float(x) for x in nums[-3:]]
    except ValueError:
        return False
    return len(c) == 3 and any(all(abs(a - b) < 0.006 for a, b in zip(c, k)) for k in INK)


def strip_stream(s):
    """Follow the current colour through save/restore (q, Q); drop every paint made while it is her ink."""
    out, pos, n, ink, stack, nums = [], 0, 0, False, [], []
    for m in TOKEN.finditer(s):
        t = m.group()
        if t[:1] in b"0123456789.+-":
            nums.append(t)
            continue
        if t == b"q":
            stack.append(ink)
        elif t == b"Q":
            ink = stack.pop() if stack else False
        elif t in COLOUR:
            ink = is_ink(nums)
        elif t in PAINT and ink:
            out += [s[pos:m.start()], b"n"]
            pos = m.end()
            n += 1
        nums = []
    out.append(s[pos:])
    return b"".join(out), n


def strip_file(src, dst):
    d = pymupdf.open(src)
    n = 0
    for p in d:
        p.clean_contents(sanitize=False)  # one stream per page
        for x in p.get_contents() + [f[0] for f in p.get_xobjects()]:
            s, k = strip_stream(d.xref_stream(x))
            if k:
                d.update_stream(x, s)
                n += k
        for a in list(p.annots() or []):
            p.delete_annot(a)
            n += 1
    d = pymupdf.open("pdf", d.tobytes())
    out = pymupdf.open()
    for p in d:
        z = 2200 / max(p.rect.width, p.rect.height)
        x = p.get_pixmap(matrix=pymupdf.Matrix(z, z))
        out.new_page(width=p.rect.width, height=p.rect.height).insert_image(pymupdf.Rect(0, 0, *p.rect.br - p.rect.tl), stream=x.tobytes("jpeg"))
    out.save(dst)
    return n


if __name__ == "__main__":
    print("marks removed:", strip_file(sys.argv[1], sys.argv[2]))
