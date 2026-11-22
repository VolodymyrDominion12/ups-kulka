---
description: Write plan.md (data model, indexes, use cases, API) for an approved spec
argument-hint: <NNN або шлях до спеки>
---

Write the implementation plan for spec: $ARGUMENTS (default: spec of the current
branch).

1. The spec must be `затверджено` (or `в роботі` when extending). If it is
   `чернетка` or still has `ПОТРЕБУЄ УТОЧНЕННЯ`, stop and suggest
   `/speckit.clarify`.
2. Read `AGENTS.md`, `backend/AGENTS.md`, `frontend/AGENTS.md`,
   `docs/architecture.md`, ADRs in `docs/adr/`, and the code of the modules
   involved (existing entities, ports, tables, `public.py` facades, the latest
   Alembic revision number).
3. Fill `plan.md` from `.specify/templates/plan-template.md`. Requirements:
   - every new filter / sort / join column has an index, written as
     "index → query" in the table; every FK has an index; no duplicate indexes;
   - every list endpoint is paginated (limit ≤ 100) with a target SQL-query count;
   - cross-module access only through `<module>.application.public`;
   - state explicitly whether the API contract changes and whether it breaks.
4. Constitution gate: list each article the plan touches and how it complies.
   If the plan must break a rule, stop and propose an ADR instead of hiding it.
5. Do not write code. Reply with the key decisions and anything the user
   should confirm.
