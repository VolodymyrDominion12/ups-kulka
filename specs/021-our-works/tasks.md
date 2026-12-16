# 021 — Задачі

Порядок — за `backend/AGENTS.md` («Додавання нової функції»). Кожна задача —
маленький крок, після якого `make check` зелений. Познач `[x]` у тому ж коміті,
де задачу зроблено. У дужках — критерій приймання зі `spec.md`, який закриває задача.

## Бекенд
- [x] Розширити `CatalogFacade` методами `products_summary_by_ids` та `product_id_by_slug` (+ unit-тест).
- [x] Домен `works` (`Work`, `WorkImage`, помилки) + unit-тести (КП: валідація полів, лімітів фото й товарів).
- [x] Порти, DTO, `WorksFacade`, use cases (`CreateWork`, `UpdateWork`, `DeleteWork`, `GetAdminWork`, `ListAdminWorks`, `ListPublicWorks`, `ListWorksByProduct`) + unit-тести з фейками (`tests/fakes/works.py`).
- [x] ORM-таблиці `works_items`, `works_media`, `works_products`, реєстрація в `db_models.py`, міграція `0011_our_works`, індекси з `plan.md`.
- [x] Репозиторій + UoW + адаптери + інтеграційні тести на PostgreSQL з `assert_max_queries` на 1 і 12 роботах (КП: відсутність N+1).
- [x] Схеми, тонкий роутер, DI-контейнер, підключення в `container.py`/`main.py`, API-тести (КП: 401/404/422/201/204).
- [x] `make openapi`.

## Фронтенд
- [x] `shared/api/storefront.ts` і `shared/api/admin.ts`: типи та клієнт `works` за `contracts/openapi.json`.
- [x] `shared/lib/works.ts` + Vitest-тести `shared/lib/__tests__/works.test.ts`.
- [x] Вітрина: `widgets/WorkGallerySection.tsx`, блок «Наші роботи» на `/tovar/[slug]`, сторінка `/nashi-roboty`, посилання в шапці/футері/sitemap (КП: SSR, 360 px).
- [x] Адмінка: `features/admin/WorksTab.tsx` та оновлення навігації `/admin` для 360 px (КП: зворотний зв'язок, 360 px).

## Завершення
- [x] `make check` і `npm run typecheck && npm test && npm run build` зелені.
- [x] Чек-лист `AGENTS.md` §7 пройдено; статус у `spec.md` → «реалізовано»; рядок у `specs/README.md` оновлено.
