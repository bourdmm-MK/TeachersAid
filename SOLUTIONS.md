# How a solution for students is written

Learned from Marianna's corrections of the first one (assignment 01, 2026-12-26, approved in version 14: "מאושרת ומצוינת").
**Read this before writing any solution, and go through the checklist before she sees it.** The rules in her words, dated, are in the
knowledge folder: `_general/כללי פתרונות.md`. A new correction goes there, here, and into the code.
Output: Word and PDF, in Hebrew. Code: `tools/hebrew_doc.py` (text, equations) and `tools/figures.py` (drawings, already in her style).

## Order inside a part
1. A drawing first, with everything the calculation will use marked on it (areas coloured, sizes written, the wanted moment as a dashed
   line with its own letter and name). Then the calculation, with the same letters.
2. New data in a part: start again. General equation → the data of each body in a brace → an equation for each body → only then compare.
3. A body that starts later: say in words that it moves for a shorter time (at time t it has been in the air for t − 1).
4. One substitution per step: a line saying what goes where ("נציב את T₂ במשוואה (6):"), under it one equation with an arrow to the
   result. Never several results in one sentence.

## Force diagrams
5. **Every body in the system has its own**, in every part, also when nothing changed: the hanging body, the pulley, the knot.
   On a knot acts the tension of the rope, not the weight of the hanging body.
6. The body stands in the **centre** of its axes. Each body has its own axes; in a coupled system the positive direction of each is its
   direction of motion. A pulley has an equation too: write it with its mass, then say the mass is zero here.
7. **All forces red**, the normal and the buoyant force too. A force at an angle is resolved **in the drawing**, components in another
   colour with helper lines. Other colours only for what is not a force (axes green, acceleration teal).
8. Equations: each with its axis (x: / y:), numbered; the numbers in one column and all equations starting at the same place.

## Look
9. Letters in drawings are 12 pt like the text: draw at the real size, never shrink. There is no page limit.
10. Each part has its own drawing; never two parts in one picture. Two graphs side by side: a wide gap between them.
11. Axis titles touch the ends of the axes: above the vertical one, right of the horizontal one.
12. Double space between parts. A formula never breaks between lines; a short part does not split between pages.

## Before showing it
**`tools/clean_pdf.py` on the finished PDF says "nothing hidden"** (her rule, 2026-12-27: she must never see hidden attachments) ·
Recompute every number separately · `check()` in `hebrew_doc.py` prints 0 Hebrew runs without direction · look at **every** page of the
PDF, not only the changed one · no letter touches a line · if her file is open (locked), save under a new name and say so · when she
approves, only the last version stays.

## Her corrections of 2026-12-26 (assignments 02 to 04)

- **Notation:** use the letters of the question. Lenses with no letters given: p and s.
- **A curved slope is not circular motion.** No mv²/R unless the question gives an arc. Solve by work and energy; for friction split the slope
  into short inclined planes of different angles, zoom in on one, draw its forces and show that the acceleration does not depend on the mass.
- **An equation is one colour, all of it** (2026-12-26): the fraction bar, the root sign and the brace take the colour of the letters. `tools/hebrew_doc.py` does it.
- **The data of a body stand right beside it** (v, h in the blue brace), never scattered over the drawing: a rule for every drawing.
  The brace and everything in it are the navy of the equations, in every assignment: `state()` in `tools/figures.py`.
- **An answer that is an equation is marked whole**, the left side too.
- The workshop's solutions are PDF only.
- **No hidden attachments in a PDF** (2026-12-27): Word attaches a copy of every equation and opens the attachments panel. `to_pdf()` removes them;
  a PDF made any other way: `tools/clean_pdf.py`.

## Her corrections of 2026-12-27 (workshop)

- **A short calculation continues on the line of its colon** when there is room. Framed formulas, fractions, roots, braces and stacked equations keep their own line (Claude's choice).
- **No negative number beside an arrow:** the sign becomes the direction of the arrow, the size is written as an absolute value (|v_y| = 5). The sign stays in the equations.
- **Two framed formulas on one line are aligned:** same frame height, same line.
- **Multiple-choice answers start under the text of their part**, not under its letter.
  The last two are built into `work/sadna/sdoc.py` only (`math()`, `options()`), not yet into `tools/hebrew_doc.py`.

## Her correction of 2026-12-27 (Yesodot, assignment 04, the prism)

- **A question with several cases: first what is common to all of them, once; then each case by itself, to its end.** Never back and forth between
  the cases. When the question is also divided into parts, the letters of the parts repeat inside each case, and each case has one drawing with
  its own angles, on its own page (this layout is Claude's choice).
