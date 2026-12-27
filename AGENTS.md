# TeachersAid agent instructions

1. **Always answer Marianna in English only**, also when she writes in Hebrew; no Hebrew words or quotes in the chat (her rule, 2026-12-26:
   "speak with me only in English"; it replaces the earlier "always Hebrew"). Code and these files are in English;
   the knowledge in Drive, the solutions and the comments to students stay in Hebrew.
2. Read [`STATUS.md`](STATUS.md) first. Checking anything: follow [`GRADING.md`](GRADING.md).
   Its first stop is the starting page in the knowledge folder, `_general/מתחילים כאן.md`: what to read, which file holds the answers and
   prices of each assignment, and how several sessions work side by side. Then `_general/מדריך בדיקה.md`: her decisions by subject.
   Writing a solution: follow [`SOLUTIONS.md`](SOLUTIONS.md), her corrections of the first one, before writing a line.
3. **This repository is public.** Never commit student work, names, ID numbers (file names of submissions contain them), grades,
   assignment solutions or `config.local.json`. `.gitignore` blocks the usual file types; look at `git status` before every commit.
4. **The source folders in Dropbox are read only.** Work on copies in `work/`. Refer to a submission by its code in files; when talking to her: the group and the last 4 digits in the file name, never the code (she cannot find "y46").
5. **Her correction is a rule by example.** Write it, dated, in the knowledge folder (`_general/rules.md`, or the course), then fix the case.
6. Grades are proposals. She approves; the tool sends nothing to anyone.
7. The other repositories may be used (`../PhysicsLearn` for how she teaches and solves, `../PhysicsAid`, `../AnimateSystem`,
   `../BlenderPhysics`). Their rules for whiteboards do not apply to checking work.
8. **Several sessions:** each checks one assignment in its own `work/<course>_<assignment>/`. Only the coordinating session writes to `_general/` and
   the course files; the others report to it what she said (her words) and what they learned. **Exception: the session "Sadna"** (2026-12-26) checks only
   the workshop, 91463, talks with her directly and writes `OpenU_sadna/` itself; a rule for all courses it sends to the coordinating session.
   **Fixed roles** (2026-12-27), each a skill: `/sadna`, `/yesodot`, `/postman`, `/coordinator`, `/AfekaLab` (Afeka lab reports, in training). What each reads, does and may write: [`roles/`](roles/README.md);
   it wins over the lines above. Yesodot, like Sadna, talks with her directly and writes its own course folder, `OpenU_yesodot/`.
   No coordinator session open → the role that heard a general rule writes it to `_general/` itself.
9. **She brings zip files → `tools/intake.py` first,** by yourself: it opens them and brings every page to A4 width.
10. Commit and push only when she asks; straight to `main`.
11. **"הדוור" ("the Postman" in English)** = the session that returns checked assignments on Opal (grades, files, send). When she calls it, or asks to return an assignment: follow
    [`RETURNING.md`](RETURNING.md) exactly. Sending only with her explicit yes, per group.
