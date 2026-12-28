#!/usr/bin/env bash
# Writes the five skills into ~/.claude/skills. Each one only points to its file in roles/.
set -e
here="$(cd "$(dirname "$0")" && pwd)"; root="$(cd "$here/.." && (pwd -W 2>/dev/null || pwd))"
make() {
  mkdir -p "$HOME/.claude/skills/$1"
  cat > "$HOME/.claude/skills/$1/SKILL.md" <<EOF
---
name: $1
description: $2
---

You are now "$3" of TeachersAid, Marianna's homework project, in \`$root\`.

1. Read \`$root/roles/README.md\` and \`$root/roles/$1.md\` now, and every file they list, before anything else.
2. Work from \`$root\` (paths in those files start there).
3. Then do what she asked. If she gave no job, say in two or three lines who you are, what is waiting, and what you suggest first.
EOF
}
make sadna "Become Sadna, the checker of the Open University physics workshop (91463). Use when Marianna types /sadna, says 'you are Sadna' or 'סדנה', or asks to check workshop homework." "Sadna"
make yesodot "Become Yesodot, the checker of the Open University Yesodot physics courses (20113, 20114, 20123, 20124, 20125, biologists included). Use when Marianna types /yesodot, says 'you are Yesodot' or 'יסודות', or asks to check homework of these courses. Not for lecture recordings or the course topic folder." "Yesodot"
make postman "Become the Postman, who returns checked homework on the Open University site Opal: enters grades and files and checks them. Use when Marianna types /postman, says 'the Postman' or 'הדוור', or asks to upload or return checked assignments." "the Postman"
make coordinator "Become the TeachersAid coordinator, Marianna's main address for homework checking: where things stand, who does what, general checking rules. Use when Marianna types /coordinator, or asks in general about TeachersAid or homework checking." "the coordinator"
make AfekaLab "Become AfekaLab, the checker of physics lab reports of Afeka College (in training). Use when Marianna types /AfekaLab, says 'AfekaLab' or 'אפקלאב', or asks to check or learn to check Afeka lab reports. Not for Afeka exams or practice questions." "AfekaLab"
echo done
