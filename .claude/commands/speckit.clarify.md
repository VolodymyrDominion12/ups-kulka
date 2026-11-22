---
description: Resolve open questions in a spec and move it to "затверджено"
argument-hint: <NNN або шлях до спеки>
---

Clarify spec: $ARGUMENTS (if empty, use the spec of the current branch name
`NNN-...`, else ask).

1. Read the spec, `specs/README.md` and the constitution.
2. Collect every `[ПОТРЕБУЄ УТОЧНЕННЯ: ...]` plus any acceptance criterion that
   is not testable, contradicts another spec, or violates the constitution.
3. Ask the user at most 5 questions, one at a time, each with 2–4 concrete
   options and your recommended option first (use AskUserQuestion).
4. After each answer, update `spec.md` right away: replace the marker, and add a
   dated line to "Прийняті рішення" (`YYYY-MM-DD: ...`).
5. When no markers remain and the user agrees, set `Статус: затверджено`, update
   the row in `specs/README.md`, run `python3 scripts/check_specs.py`.
6. Do not write plan, tasks or code.
