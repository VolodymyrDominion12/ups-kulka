# 001 — Задачі

- [x] Домен: `Product`, `Slug`, `Money`, `Tag`, помилки + unit-тести
- [x] Порти і use cases: `CreateProduct`, `GetProduct`, `ListProducts` + unit-тести з фейками
- [x] ORM-таблиці, міграція 0001, індекси
- [x] Репозиторій + інтеграційні тести з `assert_max_queries`
- [x] Схеми, роутер, DI, API-тести
- [x] Перший прогін інтеграційних і міграційних тестів на PostgreSQL (`make check`), створити `uv.lock` і `contracts/openapi.json`
- [ ] Ендпоінти керування тегами (створення/редагування) — наступний крок
- [x] Авторизація для адмін-ендпоінтів (специфікація 007-admin); `POST /catalog/tags` і `POST /catalog/products` теж вимагають токен адміна (2026-11-22, тест `test_catalog_writes_require_admin`)
