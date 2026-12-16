# 014 — Задачі

- [x] Міграція `0005_product_search` (pg_trgm + GIN).
- [x] Домен: `ProductSort` + unit-тест.
- [x] DTO/порти/repo: q, sort, on_sale + order_by.
- [x] Use case `ListProducts` + схеми/роутер.
- [x] Тести: unit + integration (`assert_max_queries`) + API.
- [x] `make openapi`.
- [x] Фронтенд: API + `CatalogControls` + сторінки + noindex.
- [x] `make check` (бекенд) і `typecheck + test + build` (фронтенд).

## Фікс пагінації та порожнього результату (2026-12-16)

Баг: `ProductGrid` будував посилання як `${basePath}?page=N`, гублячи `q`,
`sort` і `sale`. Пошук «серце» (23 товари) → «Наступні» показував усі 211.

- [x] `shared/lib/paging.ts`: `CatalogFilters`, `catalogQueryString`,
      `buildPageHref`, `hasActiveFilters` + Vitest `paging.test.ts`
      (КП: посилання зберігають фільтри; `page=1`/`newest` не в URL).
- [x] `ProductGrid` приймає `filters` і `priorityCount`; посилання через
      `buildPageHref` (КП: пагінація зберігає фільтри).
- [x] `CatalogControls` використовує `catalogQueryString`, скидає `page` при
      зміні фільтра, має кнопку «Скинути» (КП: зміна фільтра → сторінка 1).
- [x] Стан «Нічого не знайшли» + «Показати все» при активних фільтрах
      (КП: порожній результат пошуку).
- [x] Placeholder без «цифра 5» (запит давав 0 результатів) — «дракон, серце, LOL…»
      (КП: приклади в полі пошуку).
- [x] `CatalogPage` передає фільтри в сітку; `typecheck + test + build` зелені.
