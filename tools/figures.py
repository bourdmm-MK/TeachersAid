"""Drawings for solutions, in the teacher's style (SOLUTIONS.md). Needs matplotlib: run with PhysicsAid's python.

    f, (a, b) = panels([(-2.4, 2.8), (-1, 1.3)], (-2.6, 2.6))     # one drawing per body, same scale
    axes_centred(a, (-2.2, 2.3), (-2.2, 2.2)); body(a, 1.3, .8, "$A$"); force(a, 0, .4, 0, 1.2, "$N$"); save("forces.png")
    graph(ax, r"$t\\,[\\mathrm{s}]$", r"$v\\,[\\mathrm{m/s}]$", 24, 36)
Pictures go into Word at their real size (Doc.pic without a width), so 12 pt here is 12 pt on paper.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams.update({"mathtext.fontset": "stix", "font.family": "STIXGeneral", "font.size": 12})
RED, GREEN, TEAL, PURPLE, BLUE, ORANGE, GREY = "#C0232C", "#2E7D32", "#00838F", "#7A3FA0", "#1F4E9E", "#C2571A", "#555555"
NAVY = "#1F3864"  # the colour of the solution text and equations
DPI, UNIT = 220, .5  # UNIT: inches per drawing unit


def save(path):
    plt.savefig(path, dpi=DPI, bbox_inches="tight", facecolor="white")
    plt.close()


def panels(xs, y, unit=UNIT):
    """One drawing per (x0, x1) in xs, side by side at the same scale."""
    w, h, out, p = sum(b - a for a, b in xs), y[1] - y[0], [], 0
    f = plt.figure(figsize=(w * unit, h * unit))
    for a, b in xs:
        ax = f.add_axes([p / w, 0, (b - a) / w, 1])
        ax.set_xlim(a, b), ax.set_ylim(*y), ax.set_aspect("equal"), ax.axis("off")
        out.append(ax)
        p += b - a
    return f, out


def body(ax, w, h, label, colour="#DDE6F3"):
    ax.add_patch(plt.Rectangle((-w / 2, -h / 2), w, h, fc=colour, ec="black", lw=1.4, zorder=3))
    ax.text(0, 0, label, ha="center", va="center", zorder=7)


def pulley(ax, r=.55):
    ax.add_patch(plt.Circle((0, 0), r, fc="#EEE", ec="black", lw=1.4, zorder=3))
    ax.plot(0, 0, "ko", ms=4, zorder=7)


def axes_centred(ax, x=None, y=None, xl="$x$", yl="$y$"):
    """Axes through the centre of the body, behind it. x, y = (tail, head); head below tail = positive downwards."""
    k = dict(arrowstyle="->", color=GREEN, lw=1.3, shrinkA=0, shrinkB=0)
    if x:
        ax.annotate("", (x[1], 0), (x[0], 0), arrowprops=k, zorder=2)
        ax.text(x[1] + .1, 0, xl, color=GREEN, ha="left", va="center")
    if y:
        ax.annotate("", (0, y[1]), (0, y[0]), arrowprops=k, zorder=2)
        ax.text(0, y[1] + (.2 if y[1] > y[0] else -.24), yl, color=GREEN, ha="center", va="center")


def force(ax, x, y, dx, dy, label, colour=RED, off=None, ha=None):
    """An arrow with its label at the tip: beside a vertical one, above a horizontal one."""
    flat = abs(dy) < abs(dx) * .2
    off = off or ((-.1 if dx > 0 else .1, .4) if flat else (.12, 0))
    ax.annotate("", (x + dx, y + dy), (x, y), zorder=6,
                arrowprops=dict(arrowstyle="-|>", color=colour, lw=2.2, mutation_scale=16, shrinkA=0, shrinkB=0))
    ax.text(x + dx + off[0], y + dy + off[1], label, color=colour, ha=ha or ("center" if flat else "left"), va="center")


def resolved(ax, size, degrees, label):
    """A force at an angle from the origin (first quadrant), with its components and helper lines."""
    a = np.radians(degrees)
    c, s, name = size * np.cos(a), size * np.sin(a), label.strip("$")
    ax.plot([c, c, 0], [0, s, s], color=PURPLE, ls=":", lw=1.2)
    force(ax, 0, 0, c, 0, rf"${name}\cos{degrees}^\circ$", PURPLE, (-.1, -.36))
    force(ax, 0, 0, 0, s, rf"${name}\sin{degrees}^\circ$", PURPLE, (-.15, -.1), "right")
    force(ax, 0, 0, c, s, label, off=(.1, .12), ha="left")
    t = np.linspace(0, a, 30)
    ax.plot(.5 * np.cos(t), .5 * np.sin(t), color=GREY, lw=1.2)
    ax.text(.52, .36, rf"${degrees}^\circ$", color=GREY, va="center")


def graph(ax, xl, yl, xmax, ymax, grid=True):
    """A graph from (0,0); the titles touch the ends of the axes."""
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.set_xlim(0, xmax), ax.set_ylim(0, ymax)
    k = dict(xycoords="axes fraction", textcoords="offset points", annotation_clip=False)
    ax.annotate(xl, (1, 0), (4, 0), ha="left", va="center", **k)
    ax.annotate(yl, (0, 1), (0, 3), ha="center", va="bottom", **k)
    if grid:
        ax.grid(alpha=.3)


def state(ax, x, y, lines, side=1, color=NAVY, step=.52):
    """v, h, ... of one point of the motion, in a brace right beside the body, in the colour of the equations (her rule).
    side=1: the text is to the right of (x, y); side=-1: to the left."""
    n = len(lines)
    h = max(n * step / 2, .4)
    s = np.linspace(-1, 1, 201)
    b = .22 - .13 * np.tanh(7 * (1 - abs(s)))
    b = np.where(abs(s) < .12, b - .1 * (1 - abs(s) / .12), b)
    ax.plot(x + side * b, y + s * h, color=color, lw=1.3)
    for i, line in enumerate(lines):
        ax.text(x + side * .36, y + (n - 1) * step / 2 - i * step, line, color=color, ha="left" if side > 0 else "right", va="center")


def hebrew(text):
    """matplotlib writes left to right: a Hebrew word is reversed. Use with fontfamily="David"."""
    return text[::-1]
