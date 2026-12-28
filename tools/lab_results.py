"""Afeka lab reports: find every "value ± error" in a report and check how it is written (Marianna's rule 2, 2026-12-27).

    python -I tools/lab_results.py report.pdf                     list of findings
    python -I tools/lab_results.py report.pdf decisions.json      fails until every finding has a decision

Three checks, 1 point each: rounding (error to 2 significant figures), digits (value stops at the same place as the error),
form (same power of 10). They hold for EVERY result with ±, measured ones too: r = 0.19 ± 0.001 loses a point (0.190).
Made after that one was seen and wrongly excused. The next digit decides, for the error and for the value (5 and up goes up, below 5 goes down): 987 ± 150 is
990 ± 150, never 980. The program sees it only when the unrounded number is written in the text of this page or the one before;
a number read from a picture of Excel: by eye.
Units too: missing, or of another kind (a length in kg).
An error with ONE figure (her rule, 2026-12-27): wrong for a calculated value, fine for a value measured directly with an instrument
(the error is then the instrument's). The program cannot tell which, so the decision must say it: "measured with a ruler, 1" = the
one-figure finding is dropped and 1 point stays for the others. The digits must match in both cases (290 ± 0.1 is wrong either way).
decisions.json: {"9.1": 2, "5.1": "same as 4.1", ...}. A number must be the full count of findings. Anything less needs her own words:
"Marianna: <a sentence>", and that sentence must stand in the rules file. My own reason in words is refused.
"12.4 is another quantity: <which>, 0" = the program took a number that is not this result before rounding; the last number is the points that stay.
Vague words: "close" 3, "small" and the like 3 to 5.
Tables are not read: look at them by eye.
"""
import json
import re
import sys
import unicodedata
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pymupdf

PM = "[±\uf0b1]"
NUM = r"(?:\d+(?:[.,]\d+)?|[.,]\d+)"
POWER = rf"(?:\*?10\^?\(?(-?\d+)\)?)"


def flat(t):
    t = unicodedata.normalize("NFKC", t).replace("_", "")  # bold digits, blanks of the form
    for a, b in (("\uf0d7", "*"), ("⋅", "*"), ("·", "*"), ("∙", "*"), ("×", "*"), ("∗", "*"), ("\u2212", "-"), ("−", "-"), ("–", "-"), ("\uf02d", "-"),
                 ("\uf028", "("), ("\uf029", ")"), ("\uf03d", "=")):
        t = t.replace(a, b)
    return t


def figures(s):
    return len(s.replace(".", "").lstrip("0"))


def places(s):
    """Decimal places where the number may stop: -1 = tens. A whole number ending in zeros may stop at any of them."""
    if "." in s:
        return {len(s.split(".")[1])}
    z = len(s) - len(s.rstrip("0")) if s.strip("0") else 0
    return {-i for i in range(z + 1)}


def check(v, e, pv, pe):
    out = []
    ok = figures(e) == 2 or ("." not in e and len(e.strip("0")) <= 2 <= len(e))
    if not ok:
        out.append("rounding" if figures(e) > 2 else "rounding (one figure)")
    if (pv or 0) != (pe or 0):
        out.append("form")
    stop = places(e)
    if "." not in e and len(e) > 2:  # 150 stops at the tens: its second significant figure
        stop = {max(min(stop), 2 - len(e))}
    if not {a - (pv or 0) for a in places(v)} & {a - (pe or 0) for a in stop}:
        out.append("digits")
    return out


KIND = {"length": ("m", "cm", "mm"), "mass": ("kg", "g", "gr"), "time": ("s", "sec", "ms")}
SYMBOL = {"r": "length", "l": "length", "L": "length", "ℓ": "length", "h": "length", "m": "mass", "M": "mass", "T": "time", "t": "time"}


def unit_check(left, after):
    """after = the text behind the error. Only a plain unit is judged; a compound one (kg*m^2) is left to the eye."""
    u = re.match(r"[)\s]*[\[(]?([A-Za-zΩ°%μ]+)([^A-Za-z]?)", after)
    if not u:
        return ["no units"] if not re.search(r"[A-Za-zΩ°%]", after) else []
    sym = re.search(r"(?<![/A-Za-z])([A-Za-zℓ])[\dA-Za-z]{0,3}=[^=]*$", left)
    kind = sym and SYMBOL.get(sym[1])
    unit = u[1].lower()
    if kind and u[2] in ("", "]", ")", ".", ",") and unit not in KIND[kind] and any(unit in v for v in KIND.values()):
        return [f"wrong unit ({kind} in {unit})"]
    return []


def rounded_wrong(x, place, text):
    """Her rule (2026-12-27): the next digit decides, 5 and up goes up, below 5 goes down. The unrounded number near the result, or None."""
    x, unit = Decimal(x), Decimal(1).scaleb(-place)
    for raw in re.findall(r"=(\d+(?:\.\d+)?)", text):
        n = Decimal(raw)
        right = (n / unit).quantize(Decimal(1), ROUND_HALF_UP) * unit
        if right and n != right and abs(n - x) < unit and right != x:
            return raw
    return None


def error_place(e):
    """Where the error stops: 0.15 -> 2, 15 -> 0, 150 -> -1 (its second significant figure)."""
    return len(e.split(".")[1]) if "." in e else min(0, 2 - len(e))


def cut_down(e, text):
    """The error: 0.349 -> 0.35 and 0.344 -> 0.34."""
    raw = rounded_wrong(e, error_place(e), text) if figures(e) == 2 or ("." not in e and len(e) > 2 and len(e.rstrip("0")) <= 2) else None
    return [f"rounding down ({raw})" if Decimal(raw) > Decimal(e) else f"rounding up ({raw})"] if raw else []


def value_round(v, e, text):
    """The value, at the place where the error stops: with 150, 984 -> 980, but 985 and 987 -> 990. "Only 990", so 980 for 987 is wrong."""
    place = len(v.split(".")[1]) if "." in v else error_place(e) if "." not in e else 0
    if place < 0 and not v.endswith("0" * -place):  # 987 ± 150 was not rounded at all: that is "digits"
        return []
    raw = rounded_wrong(v, place, text)
    return [f"value rounding ({raw})"] if raw else []


def results(page):
    words = page.get_text("words")
    near_text = "".join(flat(page.parent[n].get_text()) for n in (page.number - 1, page.number) if n >= 0)
    near_text = re.sub(r"\s", "", near_text)
    for w in sorted((w for w in words if re.search(PM, w[4])), key=lambda w: (w[1], w[0])):
        y, h = (w[1] + w[3]) / 2, w[3] - w[1]
        near = [v for v in words if v[1] - 1 < y < v[3] + 1 or (abs((v[1] + v[3]) / 2 - y) < h * .75 and re.fullmatch(r"[-−\u2212\uf02d]?\d{1,2}", v[4]))]
        a, b = re.split(PM, w[4], maxsplit=1)
        left = flat("".join(v[4] for v in sorted(near, key=lambda v: v[0]) if w[0] - 170 < v[0] < w[0] and v is not w) + a)
        right = flat(b + "".join(v[4] for v in sorted(near, key=lambda v: v[0]) if w[0] < v[0] < w[2] + 150 and v is not w))
        m, n = re.search(rf"({NUM}){POWER}?\)?$", left), re.match(rf"({NUM})(\))?{POWER}?", right)
        box = pymupdf.Rect(w[:4])
        if m and re.search(r"[\d.*^-]$", left[:m.start()]):  # the tail of a longer number, such as the 3 of 10^-3
            m = None
        if not m or not n:
            yield box, None, left[-25:] + " ± " + right[:25], []  # a general formula, an empty blank, or a value the program cannot read
            continue
        v, e = (("0" if x[0] in ".," else "") + x.replace(",", ".") for x in (m[1], n[1]))
        pv, pe = (int(x) if x else None for x in (m[2], n[3]))
        if n[2] and pv is None:  # (5.4 ± 0.3)·10^-3: one power for both
            pv = pe
        bad = check(v, e, pv, pe) + cut_down(e, near_text)
        if (pv or 0) == (pe or 0) and not any(b.startswith("rounding") for b in bad):  # rounding is one check, 1 point
            bad += value_round(v, e, near_text)
        yield box, (v, e, pv, pe), f"{v}{f'e{pv}' if pv else ''} ± {e}{f'e{pe}' if pe else ''}", bad + unit_check(left, right[n.end():])


CLOSE = "קרוב קרובה קרובים קרובות כמעט דומה דומים דומות".split()  # instead of saying whether the ranges overlap: 3
VAGUE = CLOSE + "קטן קטנה קטנים קטנות גדול גדולה גדולים גדולות נמוך נמוכה גבוה גבוהה זניח זניחה".split()  # small, large, low, high, negligible: 3 to 5


def vague_words(doc):
    """Words without a number, from the first summary on. "Close" 3; "the errors came out small" 3 to 5 (hers, 2026-12-27; when 3 and when 5 is not said)."""
    on = False
    for p in doc:
        words = [w[4] for w in p.get_text("words")]
        on = on or any(re.search("סיכום|מסקנות", w) for w in words)
        n = 0
        for i, w in enumerate(words):
            bare = re.sub(r"[^א-ת]", "", w)
            if on and any(bare.lstrip(x) in VAGUE or bare in VAGUE for x in ("ה", "ו", "ב", "ל", "ש")):
                n += 1
                close = any(bare.lstrip(x) in CLOSE or bare in CLOSE for x in ("ה", "ו", "ב", "ל", "ש"))
                yield f"w{p.number + 1}.{n}", " ".join(words[max(0, i - 6):i + 5]), "vague word, 3" if close else "vague word, 3 to 5"


def rules_text():
    root = Path(__file__).resolve().parent.parent
    conf = (root / "config.local.json").read_text(encoding="utf-8")
    base = re.search(r'"([^"]*HomeAssignments)', conf)
    base = Path(base[1].replace("\\\\", "/")) if base else Path("G:/My Drive/PhysicsAid/KnowledgeBase/HomeAssignments")
    return " ".join((base / "Afeka_Lab" / "כללי בדיקה.md").read_text(encoding="utf-8").split())


def refused(d, bad, same):
    """Why this decision does not count, or None."""
    if d is None:
        return "NO DECISION"
    vague = bad[:1] in (["vague word, 3"], ["vague word, 3 to 5"])
    if vague and isinstance(d, (int, float)):
        return None if d == 3 or (d in (4, 5) and bad[0].endswith("5")) else f"{d} is not her price ({bad[0]})"
    if isinstance(d, (int, float)):
        return None if d == len(bad) and bad else f"{d} is not the full count, {len(bad)}"
    if d.startswith("same as "):
        return None if same and d == f"same as {same}" else "not the same result"
    if d.startswith("Marianna: "):
        return None if len(d) > 25 and " ".join(d[10:].split()) in rules_text() else "these words are not in the rules file"
    m = re.fullmatch(r"measured with .{3,}, (\d+)", d)
    if m and "rounding (one figure)" in bad:
        return None if int(m[1]) == len(bad) - 1 else f"{m[1]} is not the count without the one-figure finding, {len(bad) - 1}"
    if vague and re.match(r"(not about a result|number given|overlap stated): .{4,}", d):
        return None
    if d.startswith("pure number: ") and bad == ["no units"]:  # a friction coefficient has no units
        return None
    m = re.fullmatch(r"([\d.]+) is another quantity: .{3,}, (\d+)", d)  # the program met a number that is not this result before rounding
    if m and any(f"({m[1]})" in b for b in bad):
        rest = sum(f"({m[1]})" not in b for b in bad)
        return None if int(m[2]) == rest else f"{m[2]} is not the count without it, {rest}"
    if d.startswith("read by eye: ") and not bad:
        return None
    return "my own reason, not hers"


def main(path, decisions=None):
    given = json.load(open(decisions, encoding="utf-8")) if decisions else None
    seen, total, missing = {}, 0, []
    for p in pymupdf.open(path):
        for i, (_, key, text, bad) in enumerate(results(p), 1):
            name = f"{p.number + 1}.{i}"
            note = "NOT READ, look at it" if key is None else (f"-{len(bad)}: " + ", ".join(bad) if bad else "ok")
            same = seen.get(key) if key else None
            if same and bad:
                note += f"  (same as {same})"
            if key:
                seen.setdefault(key, name)
            line = f"{name:6} {text:34} {note}"
            if given is not None and (bad or key is None):
                d = given.get(name)
                why = refused(d, bad, same)
                if why:
                    missing.append(name)
                    line += f"   <-- {why}"
                else:
                    line += f"   -> {d}"
                    n = re.fullmatch(r"(?:measured with|[\d.]+ is another quantity:) .*, (\d+)", str(d))
                    total += d if isinstance(d, (int, float)) else int(n[1]) if n else 0
            print(line)
    for name, text, kind in vague_words(pymupdf.open(path)):
        why = refused(given.get(name), [kind], None) if given is not None else None
        d = given.get(name) if given is not None else ""
        print(f"{name:6} {kind}: {text}   {'<-- ' + why if why else '-> ' + str(d) if d != '' else ''}")
        if why:
            missing.append(name)
        elif isinstance(d, (int, float)):
            total += d
    print("Every calculated value and error that reads ok: work both out again and look at the next digit (0.0647 written 0.064 and 57.287 written 57.28 were missed).")
    print("Tables: compare every value column with its error column by eye.")
    if given is not None:
        print("points off:", total)
        if missing:
            raise SystemExit("NOT DONE: " + ", ".join(missing))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(*sys.argv[1:3])
