"""Marks a whole group and checks that circles, score labels and scores agree.

batch.py FOLDER [CODE ...]      FOLDER/sub/CODE.pdf + FOLDER/checks/CODE.json  ->  FOLDER/out/CODE.pdf
After marking, about.py checks that every comment stands beside the place it is about: "WRONG PLACE" = move the comment, or name its place.
Codes are anonymous (y01, y02 ...), never a name or an ID. Every session works in a FOLDER of its own under work/.
"""
import concurrent.futures as cf
import json
import pathlib
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import about  # noqa: E402

root = pathlib.Path(sys.argv[1])
(root / "out").mkdir(exist_ok=True)


def one(code):
    check = root / "checks" / f"{code}.json"
    c = json.loads(check.read_text(encoding="utf-8"))
    items = [i for page in c["pages"].values() for i in page]
    lost = sum(i[3] for i in items if i[0] == "minus")
    labels = [i[3].split("/") for i in items if i[0] == "score"]
    got, top, total = sum(int(a) for a, _ in labels), sum(int(b) for _, b in labels), sum(v for v in c["scores"].values() if v != "X")  # X = a cancelled question
    note = "" if not c["scores"] or got == total == top - lost else f"MISMATCH scores {total}, labels {got}, circles leave {top - lost} | "
    r = subprocess.run([sys.executable, "-X", "utf8", str(pathlib.Path(__file__).with_name("mark.py")), str(root / "sub" / f"{code}.pdf"),
                        str(check), str(root / "out" / f"{code}.pdf")], capture_output=True, text=True, encoding="utf-8")
    if r.returncode == 0:
        note += "".join(f"WRONG PLACE {b} | " for b in about.check(root, code))
    return f"{code} {note}{(r.stdout + r.stderr[-600:]).strip()}".replace("\n", " | ")


if __name__ == "__main__":
    codes = sys.argv[2:] or sorted(p.stem for p in (root / "checks").glob("*.json"))
    with cf.ThreadPoolExecutor(4) as pool:
        print(*pool.map(one, codes), sep="\n")
