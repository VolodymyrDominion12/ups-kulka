---
description: Implement the next open tasks of a spec, test-first, one task at a time
argument-hint: <NNN> [номер задачі або "all"]
---

Implement spec: $ARGUMENTS (default: spec of the current branch, next open task).

1. The spec must be `в роботі` with a filled `plan.md` and `tasks.md`; otherwise
   stop and name the missing step.
2. Read `AGENTS.md`, the relevant `backend/AGENTS.md` / `frontend/AGENTS.md`,
   then `spec.md`, `plan.md`, `tasks.md`.
3. For each task, in order:
   a. write the test first (unit / integration / architecture / Vitest) and see
      it fail for the right reason;
   b. write the smallest code that makes it pass, following the plan;
   c. run the checks for the touched side (`cd backend && make check`;
      `cd frontend && npm run typecheck && npm test`);
   d. mark the task `[x]` in `tasks.md`.
4. If reality differs from the plan (a new column, another endpoint shape, a
   rejected approach), update `plan.md` in the same step and tell the user.
   If it changes *behaviour* in `spec.md`, stop and ask before continuing.
5. If the API changed: `make openapi` and update the types in
   `frontend/src/shared/api/`.
6. Never weaken, skip or delete existing tests to get green.
7. When all tasks are done, run `/speckit.analyze` logic for this spec, then set
   `Статус: реалізовано` and update `specs/README.md`.
8. Do not commit unless the user asked. Suggested message:
   `feat(<module>): <what> (spec NNN)`.
