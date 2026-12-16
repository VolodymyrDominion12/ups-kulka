# 022 — Задачі

Порядок — за `backend/AGENTS.md` («Додавання нової функції»). Кожна задача —
маленький крок, після якого `make check` зелений. Познач `[x]` у тому ж коміті,
де задачу зроблено. У дужках — критерій приймання зі `spec.md`, який закриває задача.

## Бекенд
- [x] Додати `integrations_secret_key` у `Settings` та розширити `CatalogFacade` методом `product_for_social`.
- [x] Домен `integrations` (`Integration`, `SocialPublication`, `ProviderType`, `render_caption`, валідація, помилки) + unit-тести (КП: валідація провайдерів).
- [x] Шифрування секретів `SecretCipher` (`integrations/infrastructure/crypto.py`) + unit-тести (КП: ADR 0005, маскування, автентичність).
- [x] Порти, DTO, use cases (`List/Get/Create/Update/Delete/TestIntegration`, `PublishToSocials`, `ListSocialPublications`, `RetrySocialPublication`) + unit-тести з фейками (`tests/fakes/integrations.py`).
- [x] HTTP-адаптери `HttpSocialPublisher` (Instagram, Facebook, TikTok Photo Post, Telegram, Webhook + `dry_run`) + unit-тести через `httpx.MockTransport` (КП: незалежні помилки каналів, retry).
- [x] ORM-таблиці `integrations_channels`, `integrations_publications`, реєстрація в `db_models.py`, міграція `0012_social_integrations`, індекси з `plan.md`.
- [x] Репозиторії + UoW + адаптери + інтеграційні тести на PostgreSQL з `assert_max_queries` на 1 і 12 записах (КП: відсутність N+1, історія при видаленні інтеграції).
- [x] Схеми, тонкий роутер, DI-контейнер, підключення в `container.py`/`main.py`, API-тести (КП: 401/404/422, секрети не повертаються).
- [x] `make openapi`.

## Фронтенд
- [x] `shared/api/admin.ts`: типи та клієнт інтеграцій і публікацій за `contracts/openapi.json`.
- [x] `shared/lib/integrations.ts` + Vitest-тести `shared/lib/__tests__/integrations.test.ts`.
- [x] `features/admin/IntegrationsTab.tsx`: список, створення/редагування, тест підключення, журнал публікацій із повтором (КП: 360 px).
- [x] `features/admin/SocialPublishPanel.tsx` та інтеграція в `QuickPublishTab`, `CatalogManageTab`, `WorksTab` з кнопкою «Скопіювати текст» (КП: кроспостинг товарів і робіт).

## Завершення
- [x] `make check` і `npm run typecheck && npm test && npm run build` зелені.
- [x] Чек-лист `AGENTS.md` §7 пройдено; статус у `spec.md` → «реалізовано»; рядок у `specs/README.md` оновлено.
