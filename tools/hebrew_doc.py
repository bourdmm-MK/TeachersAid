"""Word documents in Hebrew with real, editable equations; then a PDF made by Word itself.

    d = Doc(); d.p("text with $v_0$ inside"); d.eq(r"v &= v_0+at \\\\ &= 5"); d.save("x.docx"); to_pdf("x.docx")

Text direction is written into every paragraph and run, so it does not depend on the reader's settings. Latin words are
separate left-to-right runs. Equations are written in a small part of LaTeX (see `omml`).
"""
import os
import re
import subprocess

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

PART_GAP = 26  # points before each part of a solution, so that the parts stand apart (teacher, 2026-12-26)
M = "http://schemas.openxmlformats.org/officeDocument/2006/math"
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
SYMBOL = {"cdot": "·", "to": "→", "le": "≤", "ge": "≥", "pm": "±", "approx": "≈", "ne": "≠", "mu": "μ", "rho": "ρ", "Delta": "Δ",
          "sum": "Σ", "quad": "\u2003", "circ": "°", "alpha": "α", "theta": "θ", ",": "\u2009"}
UPRIGHT = {"sin", "cos", "tan", "max", "min"}


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;")


def omml(tex, color=None):
    """LaTeX subset -> Word equation: ^ _ \\frac \\sqrt \\text \\cases{a;b} \\sin... Greek, and & with \\\\ for aligned lines."""
    pos = 0
    col = f'<w:color w:val="{color}"/>' if color else ""
    # the colour of the sign itself (fraction bar, root, brace): the same as the text around it (her rule, 2026-12-26)
    ctrl = f'<m:ctrlPr><w:rPr><w:rFonts w:ascii="Cambria Math" w:hAnsi="Cambria Math"/>{col}</w:rPr></m:ctrlPr>'

    def run(t, plain=False):
        sty = '<m:rPr><m:sty m:val="p"/></m:rPr>' if plain else ""
        return f'<m:r>{sty}<w:rPr><w:rFonts w:ascii="Cambria Math" w:hAnsi="Cambria Math"/>{col}</w:rPr><m:t xml:space="preserve">{esc(t)}</m:t></m:r>'

    def raw():
        nonlocal pos
        assert tex[pos] == "{", tex[pos:]
        depth, start = 0, pos + 1
        while True:
            depth += {"{": 1, "}": -1}.get(tex[pos], 0)
            pos += 1
            if not depth:
                return tex[start:pos - 1]

    def atom():
        nonlocal pos
        c = tex[pos]
        if c == "{":
            return inner(raw())
        if c == "\\":
            m = re.match(r"\\([A-Za-z]+|,)", tex[pos:])
            pos += m.end()
            n = m.group(1)
            if n == "frac":
                a, b = raw(), raw()
                return f"<m:f><m:fPr>{ctrl}</m:fPr><m:num>{inner(a)}</m:num><m:den>{inner(b)}</m:den></m:f>"
            if n == "sqrt":
                return f'<m:rad><m:radPr><m:degHide m:val="1"/>{ctrl}</m:radPr><m:deg/><m:e>{inner(raw())}</m:e></m:rad>'
            if n == "text":
                return run(raw(), True)
            if n == "cases":
                rows = "".join(f"<m:e>{inner(x)}</m:e>" for x in raw().split(";"))
                return ('<m:d><m:dPr><m:begChr m:val="{"/><m:endChr m:val=""/>' + ctrl + '</m:dPr><m:e><m:eqArr>' + rows + "</m:eqArr></m:e></m:d>")
            if n in UPRIGHT:
                return run(n if n in ("max", "min") else f"\u2009{n}\u2009", True)
            return run(SYMBOL[n], n in ("sum", "Delta"))
        m = re.match(r"\d+(?:\.\d+)?", tex[pos:])
        pos += m.end() if m else 1
        if m:
            return run(m.group(), True)
        return run({"-": "−", "*": "·"}.get(c, c), c in "()[]=+-<>,|&")

    def inner(t):
        return omml(t, color)

    out = []
    while pos < len(tex):
        if tex[pos] == " ":
            pos += 1
            continue
        a = atom()
        s = {}
        while pos < len(tex) and tex[pos] in "^_":
            k = tex[pos]
            pos += 1
            s[k] = atom()
        if len(s) == 2:
            a = f"<m:sSubSup><m:e>{a}</m:e><m:sub>{s['_']}</m:sub><m:sup>{s['^']}</m:sup></m:sSubSup>"
        elif "_" in s:
            a = f"<m:sSub><m:e>{a}</m:e><m:sub>{s['_']}</m:sub></m:sSub>"
        elif "^" in s:
            a = f"<m:sSup><m:e>{a}</m:e><m:sup>{s['^']}</m:sup></m:sSup>"
        out.append(a)
    return "".join(out)


def math(tex, color=None):
    rows = tex.split(r"\\")
    body = omml(tex, color) if len(rows) == 1 else "<m:eqArr><m:eqArrPr>" + (
        '<m:rSpRule m:val="3"/><m:rSp m:val="760"/>' if r"\frac" in tex else '<m:rSpRule m:val="1"/>') + "</m:eqArrPr>" + "".join(
        f"<m:e>{omml(r, color)}</m:e>" for r in rows) + "</m:eqArr>"
    return f'<m:oMath xmlns:m="{M}" xmlns:w="{W}">{body}</m:oMath>'


class Doc:
    def __init__(self, font="David", size=12, margin=2.2):
        self.d, self.font, self.size = Document(), font, size
        s = self.d.sections[0]
        s.page_width, s.page_height = Cm(21), Cm(29.7)
        s.left_margin = s.right_margin = Cm(margin)
        s.top_margin = s.bottom_margin = Cm(2)
        n = self.d.styles["Normal"]
        n.font.name, n.font.size = font, Pt(size)
        f = n.element.rPr.rFonts
        for k in ("ascii", "hAnsi", "cs", "eastAsia"):
            f.set(qn("w:" + k), font)
        x = OxmlElement("w:szCs")
        x.set(qn("w:val"), str(size * 2))
        n.element.rPr.append(x)
        n.element.rPr.append(parse_xml(f'<w:lang xmlns:w="{W}" w:val="en-US" w:bidi="he-IL"/>'))
        n.paragraph_format.space_after, n.paragraph_format.line_spacing = Pt(4), 1.15
        self.place = self.d

    def _par(self, rtl=True):
        p = self.place.add_paragraph()
        if rtl:
            p._p.get_or_add_pPr().insert_element_before(OxmlElement("w:bidi"), "w:spacing", "w:ind", "w:jc", "w:rPr")
        return p

    def _run(self, p, t, bold, color, size, rtl):
        r = p.add_run(t)
        pr = r._r.get_or_add_rPr()
        r.bold = bold or None
        if bold:
            pr.append(OxmlElement("w:bCs"))
        if color:
            r.font.color.rgb = RGBColor.from_string(color)
        if size:
            r.font.size = Pt(size)
            x = OxmlElement("w:szCs")
            x.set(qn("w:val"), str(int(size * 2)))
            pr.append(x)
        if rtl:
            pr.append(OxmlElement("w:rtl"))

    def p(self, text, bold=False, color=None, size=None, item=None, center=False, keep=False, before=0, after=None, new_page=False):
        """A Hebrew paragraph. $...$ is an equation, **...** is bold, `item` is a letter that hangs at the right."""
        p = self._par()
        f = p.paragraph_format
        f.space_before, f.keep_with_next, f.page_break_before = Pt(before), keep, new_page or None
        if after is not None:
            f.space_after = Pt(after)
        if center:
            f.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if item is not None:
            f.left_indent, f.first_line_indent = Cm(0.8), Cm(-0.8)
            if item:
                self._run(p, item + ".", True, color, size, True)
                p.add_run().add_tab()
            else:
                f.first_line_indent = Cm(0)
        for part in re.split(r"(\$[^$]+\$|\*\*[^*]+\*\*)", text):
            if part.startswith("$"):
                p._p.append(parse_xml(math(part[1:-1], color)))
                continue
            b = bold or part.startswith("**")
            for t in re.split(r"([A-Za-z][A-Za-z0-9]*)", part.strip("*") if part.startswith("**") else part):
                if t:
                    self._run(p, t, b, color, size, not re.match(r"[A-Za-z]", t))
        return p

    def eq(self, tex, color=None, keep=False):
        p = self._par(rtl=False)
        p.paragraph_format.keep_with_next = keep
        p.paragraph_format.space_before = p.paragraph_format.space_after = Pt(4)
        p._p.append(parse_xml(f'<m:oMathPara xmlns:m="{M}"><m:oMathParaPr><m:jc m:val="center"/></m:oMathParaPr>{math(tex, color)}</m:oMathPara>'))

    def pic(self, path, width=None, keep=False):
        """width in cm; none = the real size of a picture from figures.py (220 dpi), so its letters keep their size."""
        if width is None:
            from PIL import Image
            width = Image.open(path).width / 220 * 2.54
        p = self._par(rtl=False)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.keep_with_next = keep
        p.add_run().add_picture(path, Cm(width))

    def beside(self, path, width, write, total=16.6):
        """Text at the right (written by `write()`), a picture at the left."""
        t = self.d.add_table(1, 2)
        t.autofit = False
        t._tbl.tblPr.insert_element_before(OxmlElement("w:bidiVisual"), "w:tblW", "w:jc", "w:tblLayout", "w:tblLook")
        a, b = t.rows[0].cells
        a.width, b.width = Cm(total - width - 0.4), Cm(width + 0.4)
        t.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for cell, job in ((a, write), (b, lambda: self.pic(path, width))):
            self.place = cell
            job()
            cell._tc.remove(cell.paragraphs[0]._p)
        self.place = self.d

    def footer(self, text):
        self.place = self.d.sections[0].footer
        p = self.p(text + " | עמוד ", size=9, color="777777", center=True)
        p._p.append(parse_xml(f'<w:fldSimple xmlns:w="{W}" w:instr="PAGE"><w:r><w:rPr><w:color w:val="777777"/><w:sz w:val="18"/><w:szCs w:val="18"/></w:rPr><w:t>1</w:t></w:r></w:fldSimple>'))
        f = self.place.paragraphs[0]._p
        f.getparent().remove(f)
        self.place = self.d

    def save(self, path):
        self.d.save(path)


def to_pdf(docx):
    a = os.path.abspath(docx).replace("'", "''")
    b = a[:-5] + ".pdf"
    ps = ("$ErrorActionPreference='Stop'; $w=New-Object -ComObject Word.Application; $w.Visible=$true; $w.DisplayAlerts=0; "
          f"try {{ $d=$w.Documents.Open('{a}',$false,$true); $d.ExportAsFixedFormat('{b}',17); $d.Close(0) }} finally {{ $w.Quit() }}")
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True, timeout=110)
    from clean_pdf import clean  # Word hides a copy of every equation in the PDF; she does not want to see them (2026-12-27)
    clean(b)
    return b


def check(path):
    """Counts Hebrew runs, and those whose direction is not written (must be 0)."""
    import re
    import docx
    from docx.oxml.ns import qn
    bad = total = 0
    for r in docx.Document(path).element.body.iter(qn("w:r")):
        if re.search("[\u05d0-\u05ea]", "".join(t.text or "" for t in r.iter(qn("w:t")))):
            total += 1
            p = r.getparent()
            bad += r.find(qn("w:rPr") + "/" + qn("w:rtl")) is None or p.find(qn("w:pPr") + "/" + qn("w:bidi")) is None
    return total, bad
