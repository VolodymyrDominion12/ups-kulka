---
description: Break plan.md into small ordered tasks in tasks.md
argument-hint: <NNN або шлях до спеки>
---

Write `tasks.md` for spec: $ARGUMENTS (default: spec of the current branch).

1. Requires a filled `plan.md`. Read `spec.md`, `plan.md`,
   `.specify/templates/tasks-template.md`.
2. Order follows `backend/AGENTS.md` → "Додавання нової функції": domain →
   ports/use cases → tables/migration → repository → schemas/router/DI →
   openapi → frontend → finish.
3. Each task: one small step that leaves `make check` green, names the files it
   touches, and has its tests in the same task (tests are never a separate
   "write tests later" task).
4. Every acceptance criterion from `spec.md` must be closed by at least one task
   (reference it as `(КП: ...)`). List any criterion without a task as an error.
5. Set `Статус: в роботі` in `spec.md`, update `specs/README.md`, run
   `python3 scripts/check_specs.py`.
