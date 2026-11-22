---
description: Create a new feature spec (specs/NNN-name/spec.md) from a plain-language description
argument-hint: <опис функції своїми словами>
---

Create a new specification for: $ARGUMENTS

1. Read `specs/README.md` (process, statuses, index) and
   `.specify/memory/constitution.md`.
2. Check the index: if an existing spec already covers this "Навіщо", propose
   extending it instead and stop until the user confirms.
3. Pick the next free number (highest used + 1; never reuse a number, including
   reserved ones listed in `specs/README.md`). Folder: `specs/NNN-short-kebab-name/`.
4. Create `spec.md` from `.specify/templates/spec-template.md`:
   - Ukrainian, business language only: no tables, classes or libraries
     (those belong in `plan.md`).
   - Every acceptance criterion must be checkable by a test or a measurement.
   - Fill "Відповідність конституції" only with the articles this feature touches.
   - Do not guess the owner's business decisions (prices, texts, limits, legal):
     write `[ПОТРЕБУЄ УТОЧНЕННЯ: ...]` instead. At most 5 such markers; for
     anything else pick a sensible default and record it under "Прийняті рішення".
   - `Статус: чернетка`.
5. Create empty `plan.md` and `tasks.md` from the templates (headers only) so the
   folder is valid.
6. Add a row to the index in `specs/README.md`.
7. Run `python3 scripts/check_specs.py`.
8. Reply with: the spec path, a 3-line summary, and the open questions as a
   numbered list. Do not write any code.
