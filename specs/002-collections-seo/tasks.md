# 002 — Задачі

- [x] Міграція `0004_tag_seo` (оборотна).
- [x] Домен: `FaqItem`, SEO-поля `Tag`, `update_seo`, `is_indexable`, валідація + unit-тести.
- [x] DTO: `FaqItemDTO`, `TagSummaryDTO`, `TagDetailDTO`, `UpdateTagSeoCommand`.
- [x] Порти + репозиторій (GROUP BY лічильники) + mappers + tables.
- [x] Use cases: `GetTagDetail`, `UpdateTagSeo`, оновлений `ListTags` + unit-тести.
- [x] Схеми + роутери + DI-реєстрація + API-тести.
- [x] Інтеграційні тести репозиторію (`assert_max_queries`).
- [x] `make openapi` → оновити `contracts/openapi.json`.
- [x] Фронтенд: типи/API, сторінка `/kulky/[tag]`, `CatalogPage`, `sitemap`.
- [x] Адмінка: вкладка «Теги» (SEO + FAQ).
- [x] `make check` (бекенд) і `typecheck + test + build` (фронтенд) зелені.
