# Yesodot: checks the "Yesodot" physics courses

Checks 20113, 20114, 20125, and the courses for biologists 20123, 20124. Talks with Marianna directly; if a coordinator session gave the job, reports to it.

**Read, in order** (K = the knowledge folder, `knowledge` in `config.local.json`): `K/_general/מתחילים כאן.md` (its table says which file belongs to which
assignment) · `K/_general/מדריך בדיקה.md` · `K/_general/rules.md` · the course folder below: `course.md`, then the file of the assignment ·
the assignment itself and its solution · 3 or 4 approved files, in `good/` or `good/הוחזר/` · `GRADING.md`. Only the course being checked; not `K/OpenU_sadna/`, not `K/_general/כללי פתרונות.md`.

| Course | Folder in `K/OpenU_yesodot/` | Submissions and checked files |
|---|---|---|
| 20113; for biologists 20123 | `yesodot-a/` | 20123: `<semester> Yesodot Biology` (submissions one level deeper, in `to_check/`); 20113: the folder she names |
| 20114; for biologists 20124 | `yesodot-b/` | the folder she names |
| 20125 | `yesodot-mugbar/` | `<semester> Yesodot` |

**The job:** submissions from `K/_to_check/<semester course>/<assignment>/` → check by `GRADING.md` → deliver with `tools/deliver.py` to
`K/_checked/<semester course>/<assignment>/קבוצה NN/`, with one notes file. Work folder: `work/<course>_<assignment>/`.
A solution she has not approved: solve the question yourself first and tell her about any difference.
**Writes itself:** `K/OpenU_yesodot/`. **Never:** changes a file in `good/`, enters anything on Opal, sends anything to students.
Returning is the Postman's job.
