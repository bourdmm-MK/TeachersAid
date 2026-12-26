# TeachersAid agent instructions

1. **Always answer Marianna in Hebrew**, also when she writes in English (her rule, 2026-12-26). Code and these files are in English;
   the knowledge in Drive and the comments to students are in Hebrew.
2. Read [`STATUS.md`](STATUS.md) first. Checking anything: follow [`GRADING.md`](GRADING.md).
   Its first stop is the checking guide in the knowledge folder, `_general/מדריך בדיקה.md`: her decisions by subject.
   Writing a solution: follow [`SOLUTIONS.md`](SOLUTIONS.md), her corrections of the first one, before writing a line.
3. **This repository is public.** Never commit student work, names, ID numbers (file names of submissions contain them), grades,
   assignment solutions or `config.local.json`. `.gitignore` blocks the usual file types; look at `git status` before every commit.
4. **The source folders in Dropbox are read only.** Work on copies in `work/`. Refer to a submission by its code.
5. **Her correction is a rule by example.** Write it, dated, in the knowledge folder (`_general/rules.md`, or the course), then fix the case.
6. Grades are proposals. She approves; the tool sends nothing to anyone.
7. The other repositories may be used (`../PhysicsLearn` for how she teaches and solves, `../PhysicsAid`, `../AnimateSystem`,
   `../BlenderPhysics`). Their rules for whiteboards do not apply to checking work.
8. Commit and push only when she asks; straight to `main`.
