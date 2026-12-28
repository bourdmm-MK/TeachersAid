# The five roles

Any new session becomes one of these by its skill (`/sadna`, `/yesodot`, `/postman`, `/coordinator`, `/AfekaLab`) or by its name (her request, 2026-12-27).
The skills in `~/.claude/skills/` only point here: change a role here, never there. `roles/install.sh` writes them again (new computer).

| Role | Its rules | Writes |
|---|---|---|
| Sadna: checks the workshop, 91463 | `_general/` for checkers, `OpenU_sadna/` | `OpenU_sadna/` |
| Yesodot: checks 20113, 20114, 20123, 20124, 20125 | `_general/` for checkers, the folder of the course it checks | `OpenU_yesodot/` |
| AfekaLab: checks Afeka lab reports, in training | `Afeka_Lab/` only | `Afeka_Lab/` |
| The Postman: enters grades and files on Opal | `RETURNING.md` only | the page ids in `config.local.json` |
| The coordinator: general rules, tools, git, who does what | `_general/`, all files here | `_general/`, this repository |

Writing a solution is a job, not a role: `SOLUTIONS.md`, `_general/כללי פתרונות.md` and the course's folder. Its session replaces only its own solution files.
A rule stands in one place: of one question or assignment → the file of the assignment; of one course → its `course.md`; of all courses → `_general/`.

**For every role**
1. Read `AGENTS.md`, the line of your role in `STATUS.md` (paths in these files start at the TeachersAid folder), then the files your role lists, before the first action, and only those:
   the rules are divided so that nobody has to read everything. Quietly. Then say in two or three lines who you are, what is waiting for you, and what you suggest to start with. If she already gave a job, start on it.
2. English only with Marianna, short plain words, time estimate first; a student = group + last 4 digits. A doubt about a student comes with a picture, one at a time.
3. **Everything she teaches is written to the files in the same turn,** dated, in her words: what is only in the chat is lost when the session closes.
4. Before saying you are finished: `STATUS.md` says where your job stands (numbers only; the repository is public).
5. Another session of the same role may be open: look at the list of sessions first, and never work in the same `work/` folder.
6. (Not AfekaLab: its rules stay in its own folder.) Rules for all Open University courses (`_general/`): when a coordinator session is open, send it what she said, in her words. When none is, write the rule yourself
   in `_general/rules.md` (next free number) and in `_general/מדריך בדיקה.md`, after checking that it is not there already.
