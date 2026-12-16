# 022 — План реалізації

Спека: [spec.md](spec.md). План описує **як**; **що і навіщо** — лише в спеці.

## Модуль і межі
Новий модуль `backend/src/ups_kulka/modules/integrations/`.
Взаємодія з іншими модулями — **лише** через `application.public`:
- `admin_auth.application.public.AdminAuthFacade` — перевірка адмінського токена;
- `catalog.application.public.CatalogFacade` — отримання знімка товару для соцмереж (`product_for_social`);
- `works.application.public.WorksFacade` — отримання знімка роботи для соцмереж (`work_for_social`).

## Домен
- `ProviderType(StrEnum)`: `instagram`, `facebook`, `tiktok`, `telegram`, `webhook`.
- `PublicationSourceType(StrEnum)`: `product`, `work`.
- `PublicationStatus(StrEnum)`: `published`, `failed`, `dry_run`.
- `Integration` (dataclass): `id`, `name`, `provider`, `is_enabled`, `auto_select`, `dry_run`, `caption_template`, `config`, `has_secret`, `secret_hint`, `last_tested_at`, `last_test_ok`, `last_test_message`, `created_at`, `updated_at`.
- `SocialPublication` (dataclass): `id`, `integration_id`, `integration_name`, `provider`, `source_type`, `source_id`, `source_title`, `status`, `caption`, `image_urls`, `external_id`, `external_url`, `error_message`, `created_at`, `updated_at`.
- Валідація конфігурації провайдера в домені (`validate_provider_config`):
  - `instagram` / `facebook` / `tiktok` / `telegram`: обов'язковий непорожній `account_id`;
  - `webhook`: обов'язковий `endpoint_url` з префіксом `http://` або `https://`;
  - `caption_template` ≤ 2000 символів; `name` 1..120 символів.
- Рендеринг підпису (`integrations/domain/caption.py`): безпечна підстановка `{name}`, `{price}`, `{description}`, `{url}` без виконання довільних формат-виразів.
- Помилки (`integrations/domain/errors.py`):
  - `InvalidIntegration` (`code = "invalid_integration"`, 422);
  - `IntegrationNotFound` (`code = "integration_not_found"`, 404);
  - `PublicationNotFound` (`code = "publication_not_found"`, 404);
  - `PublicationSourceNotFound` (`code = "publication_source_not_found"`, 404);
  - `InvalidPublicationRequest` (`code = "invalid_publication_request"`, 422).

## Модель даних
Міграція `0012_social_integrations` (down_revision `0011`, оборотна, сумісна зі старим кодом).

| Таблиця | Колонки (тип, обмеження) |
| --- | --- |
| `integrations_channels` | `id` (UUID PK), `name` (VARCHAR(120)), `provider` (VARCHAR(32), CHECK), `is_enabled` (BOOLEAN), `auto_select` (BOOLEAN), `dry_run` (BOOLEAN), `caption_template` (TEXT), `config` (JSONB), `encrypted_secret` (TEXT NULL), `secret_hint` (VARCHAR(32)), `last_tested_at` (TIMESTAMPTZ NULL), `last_test_ok` (BOOLEAN NULL), `last_test_message` (VARCHAR(500)), `created_at` (TIMESTAMPTZ), `updated_at` (TIMESTAMPTZ) |
| `integrations_publications` | `id` (UUID PK), `integration_id` (UUID NULL FK → `integrations_channels.id` ON DELETE SET NULL), `integration_name` (VARCHAR(120)), `provider` (VARCHAR(32), CHECK), `source_type` (VARCHAR(16), CHECK), `source_id` (UUID), `source_title` (VARCHAR(200)), `status` (VARCHAR(16), CHECK), `caption` (TEXT), `image_urls` (JSONB), `external_id` (VARCHAR(255)), `external_url` (VARCHAR(500)), `error_message` (TEXT), `created_at` (TIMESTAMPTZ), `updated_at` (TIMESTAMPTZ) |

## Індекси
| Індекс | Для якого запиту |
| --- | --- |
| `ix_integrations_channels_enabled_created (is_enabled, created_at, id)` | вибірка активних інтеграцій у формах публікації та адмін-список |
| `ix_integrations_channels_provider (provider)` | фільтр за типом провайдера |
| `ix_integrations_publications_integration_id (integration_id)` | покриття FK `integration_id` та фільтр журналу за інтеграцією |
| `ix_integrations_publications_source (source_type, source_id, created_at)` | історія публікацій конкретного товару або роботи |
| `ix_integrations_publications_created (created_at, id)` | загальний журнал публікацій в адмінці |

FK без індексу немає.

## Шифрування секретів (ADR 0005)
`integrations/infrastructure/crypto.py`:
- Authenticated encryption (Encrypt-then-MAC: HKDF/HMAC-SHA256 key derivation, SHA-256 CTR + HMAC-SHA256 tag, 16-byte `secrets.token_bytes` nonce, версійний префікс `v1:`).
- Ключ із `Settings.integrations_secret_key` (або деривований від `Settings.admin_secret_key` у локальному режимі).
- `mask_secret(raw)` формує `secret_hint` (`••••1234` або `••••`).

## Use cases
| Use case | Вхід → вихід | Транзакція / запити |
| --- | --- | --- |
| `ListIntegrations` | `ListIntegrationsQuery` → `list[IntegrationDTO]` | UoW, 1 запит |
| `GetIntegration` | `GetIntegrationCommand` → `IntegrationDTO` | UoW, 1 запит |
| `CreateIntegration` | `CreateIntegrationCommand` → `IntegrationDTO` | шифрування + UoW insert |
| `UpdateIntegration` | `UpdateIntegrationCommand` → `IntegrationDTO` | UoW read + update (збереження секрету якщо не передано новий) |
| `DeleteIntegration` | `DeleteIntegrationCommand` → `None` | UoW delete |
| `TestIntegration` | `TestIntegrationCommand` → `IntegrationTestDTO` | UoW read → HTTP перевірка поза транзакцією → UoW update статусу |
| `PublishToSocials` | `PublishToSocialsCommand` → `SocialPublishBatchDTO` | читання джерела й інтеграцій → публікація по кожному каналу поза транзакцією → пакетне збереження журналу |
| `ListSocialPublications` | `ListSocialPublicationsQuery` → `Page[SocialPublicationDTO]` | UoW count + list (2 запити) |
| `RetrySocialPublication` | `RetrySocialPublicationCommand` → `SocialPublicationDTO` | читання запису й інтеграції → повторна відправка → оновлення журналу |

## API
| Метод і шлях | Схема запиту → відповіді | Помилки |
| --- | --- | --- |
| `GET /api/v1/admin/integrations` | `is_enabled?`, `provider?` → `list[IntegrationOut]` | 401 |
| `POST /api/v1/admin/integrations` | `IntegrationCreateIn` → `201 IntegrationOut` | 401, 422 |
| `GET /api/v1/admin/integrations/{integration_id}` | — → `IntegrationOut` | 401, 404 |
| `PATCH /api/v1/admin/integrations/{integration_id}` | `IntegrationUpdateIn` → `IntegrationOut` | 401, 404, 422 |
| `DELETE /api/v1/admin/integrations/{integration_id}` | — → `204` | 401, 404 |
| `POST /api/v1/admin/integrations/{integration_id}/test` | — → `IntegrationTestOut` | 401, 404 |
| `POST /api/v1/admin/social-publications` | `SocialPublishIn` → `SocialPublishBatchOut` | 401, 404, 422 |
| `GET /api/v1/admin/social-publications` | `source_type?`, `source_id?`, `integration_id?`, `status?`, `limit`, `offset` → `SocialPublicationPageOut` | 401 |
| `POST /api/v1/admin/social-publications/{publication_id}/retry` | — → `SocialPublicationOut` | 401, 404, 422 |

Ламаючі зміни контракту: немає.

## Фронтенд
- `shared/api/admin.ts`: типи та методи `listIntegrations`, `createIntegration`, `updateIntegration`, `deleteIntegration`, `testIntegration`, `publishToSocials`, `listSocialPublications`, `retrySocialPublication`.
- `shared/lib/integrations.ts` + `shared/lib/__tests__/integrations.test.ts`: метадані провайдерів, форматування шаблонів підпису для прев'ю/копіювання, валідація форм інтеграцій.
- `features/admin/SocialPublishPanel.tsx`: перевикористовуваний блок вибору активних інтеграцій, редагування підпису, кнопка «Скопіювати текст поста» та відображення результатів/повтору публікації. Використовується у:
  - `QuickPublishTab.tsx` (при публікації нового товару),
  - `CatalogManageTab.tsx` (кнопка «Поділитись у соцмережі» для існуючого товару),
  - `WorksTab.tsx` (при створенні й для існуючих робіт).
- `features/admin/IntegrationsTab.tsx`: список інтеграцій, створення нової (Instagram, Facebook, TikTok, Telegram, Webhook), редагування, перевірка підключення, журнал публікацій із повтором при помилці.

## Тести
- Unit: шифрування/розшифрування + перевірка підробки тегу, `render_caption`, валідація провайдерів, усі use cases із фейковим UoW і фейковим `SocialPublisherPort` (`tests/fakes/integrations.py`), unit-тести HTTP-адаптерів через `httpx.MockTransport` (без реальної мережі).
- Integration (PostgreSQL, `assert_max_queries`): репозиторії на 1 і 12 записах, перевірка `ON DELETE SET NULL` для історії публікацій.
- API: усі ендпоінти на 401/404/422/201/204 і відсутність секретів у відповіді.
- Migrations: upgrade/downgrade/upgrade, `alembic check`, `test_foreign_keys_are_indexed`.
- Frontend (Vitest): `shared/lib/__tests__/integrations.test.ts`.

## Ризики й відкат
Відкат: `alembic downgrade 0011` видаляє таблиці `integrations_*` без впливу на інші модулі. Якщо зовнішні API соцмереж тимчасово недоступні, режим `dry_run` і кнопка «Скопіювати текст» дозволяють працювати без збоїв.
