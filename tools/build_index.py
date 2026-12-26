"""Give every checked file an anonymous code and note where the teacher's red ink is. Reads the sources, never writes there.

    build_index.py          adds files that are not in the index yet; existing codes never change

In a group (course, semester, assignment) of 6 files or more, number 01 is held out for the blind test.
"""
import csv
import os
import random
import re
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from common import CFG, INDEX, index, picture, pymupdf

COURSE = {"91463": "sadna", "20113": "yesodot-a", "20123": "yesodot-a-bio", "20125": "yesodot-mugbar",
          "20114": "yesodot-b", "20124": "yesodot-b-bio"}
NAME = re.compile(r"(20\d\d[abc])-(\d{5})-(\d\d)-(\d+)-(\d+)")
FIELDS = ["code", "course", "semester", "maman", "pages", "ink", "rich", "holdout", "path"]


def ink(rel):
    """10-pixel cells touched by red, page by page."""
    try:
        out = []
        for p in pymupdf.open(os.path.join(CFG["sources"], rel)):
            a = np.asarray(picture(p, 500, 5000)).astype(int)
            red = (a[..., 0] > 170) & (a[..., 1] < 130) & (a[..., 2] < 130) & (a[..., 0] - a[..., 1] > 80)
            h, w = red.shape
            out.append(int(red[:h // 10 * 10, :w // 10 * 10].reshape(h // 10, 10, w // 10, 10).any((1, 3)).sum()))
        return rel, out
    except Exception as e:
        return rel, str(e)


def main():
    old = list(index().values()) if os.path.exists(INDEX) else []
    have = {NAME.search(r["path"]).groups() for r in old}
    todo = []
    for d in CFG["source_folders"]:
        for a, _, fs in os.walk(os.path.join(CFG["sources"], d)):
            for f in fs:
                m = NAME.search(f)
                if f.lower().endswith(".pdf") and m and m.groups() not in have and m.group(2) in COURSE:
                    todo.append(os.path.relpath(os.path.join(a, f), CFG["sources"]).replace("\\", "/"))
    best = {}
    with ProcessPoolExecutor(6) as ex:
        for rel, v in ex.map(ink, todo, chunksize=6):
            if isinstance(v, str):
                print("could not read a file:", v)
                continue
            k = NAME.search(rel).groups()
            if sum(v) > 20 and (k not in best or sum(v) > sum(best[k][1])):  # 20 cells or fewer: not checked yet
                best[k] = (rel, v)
    groups = defaultdict(list)
    for k, x in best.items():
        groups[(COURSE[k[1]], k[0], k[2])].append(x)
    random.seed(7)
    rows = old[:]
    for g, files in sorted(groups.items()):
        n = max([int(r["code"].split("_")[-1]) for r in old if (r["course"], r["semester"], r["maman"]) == g] or [0])
        random.shuffle(files)
        for i, (rel, v) in enumerate(files, n + 1):
            rows.append(dict(code="_".join(g) + f"_{i:02d}", course=g[0], semester=g[1], maman=g[2], pages=len(v), ink=sum(v),
                             rich=" ".join(str(p) for p, c in enumerate(v, 1) if c > 90),
                             holdout=int(n == 0 and i == 1 and len(files) >= 6), path=rel))
    os.makedirs(os.path.dirname(INDEX), exist_ok=True)
    with open(INDEX, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        w.writerows(rows)
    print("new files:", len(rows) - len(old), "| in the index:", len(rows))


if __name__ == "__main__":
    main()
