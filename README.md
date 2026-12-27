# TeachersAid

Tools that help teachers. First job: **checking homework, quizzes and exams the way the teacher checks them**, starting with physics
courses of the Open University of Israel. The teacher teaches it with checked examples, corrects its proposals, and approves every grade.

- **Code is here. Knowledge and student work are not:** this repository is public. Rules learned, solutions and the index live in a
  private Google Drive folder; the checked files stay where they were and are only read.
- How an assignment is checked, step by step: [`GRADING.md`](GRADING.md). How a solution is written: [`SOLUTIONS.md`](SOLUTIONS.md). Where the project stands: [`STATUS.md`](STATUS.md).

- Fixed roles a session can take, each a skill (`/sadna`, `/yesodot`, `/postman`, `/coordinator`, `/AfekaLab`): [`roles/`](roles/README.md).

## Tools (`tools/`)

| Tool | What it does |
|---|---|
| `build_index.py` | gives every checked file an anonymous code; marks where the red ink is; holds files out for blind tests |
| `show.py` | pictures of a submission: as checked, or `--blind` (without the teacher's marks) |
| `deductions.py` | cuts out the area round every blue-circled deduction in a group of files |
| `mark.py` | writes a proposed check on a copy of a submission: cover with scores, red marks and comments |
| `pages.py` | pictures of a submission's pages with a ruler, for placing the marks of `mark.py` |
| `strip_ink.py` | removes the teacher's marks from a checked PDF |
| `hebrew_doc.py` | writes a Hebrew Word document with editable equations, and its PDF (needs Word); `check()` tests the direction of the text |
| `figures.py` | force diagrams and graphs in her style (needs matplotlib) |

## Setup

`uv venv .venv`, then `uv pip install --python .venv/Scripts/python.exe -r requirements.txt`. Copy `config.example.json` to
`config.local.json` and fill in the folders. Run with `PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe tools/<tool>.py`.
