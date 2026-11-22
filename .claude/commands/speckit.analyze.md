---
description: Cross-check spec ↔ plan ↔ tasks ↔ code and report drift (read-only)
argument-hint: <NNN | all>
---

Analyze: $ARGUMENTS (default: spec of the current branch; `all` = every spec).

Read-only: change nothing, only report.

1. Run `python3 scripts/check_specs.py --strict`.
2. For each spec in scope check:
   - every acceptance criterion in `spec.md` has a task and a test that proves it
     (find the test by name / assertion; quote file:line);
   - every table, index, endpoint and use case in `plan.md` exists in code
     (`backend/src`, migrations, `contracts/openapi.json`, `frontend/src`);
   - tasks marked `[ ]` that are already done in code, and `[x]` that are not;
   - code or endpoints with no spec at all (grep routers, frontend routes);
   - the status matches reality.
3. Report a table: `spec | finding | evidence | suggested fix`, most severe
   first (behaviour without spec > untested criterion > stale status/tasks).
4. Offer to apply the fixes to the spec files; apply only after the user agrees.
