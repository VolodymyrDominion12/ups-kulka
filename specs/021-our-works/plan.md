# 021 — План реалізації

Спека: [spec.md](spec.md). План описує **як**; **що і навіщо** — лише в спеці.

## Модуль і межі
Новий модуль `backend/src/ups_kulka/modules/works/`.
Взаємодія з іншими модулями — **лише** через `application.public`:
- `admin_auth.application.public.AdminAuthFacade` — перевірка адмінського токена;
- `media.application.public.MediaFacade` — перевірка та знімки завантажених фото (`get_assets`);
- `catalog.application.public.CatalogFacade` — пакетна перевірка та отримання коротких карток товарів (`products_summary_by_ids`, `product_id_by_slug`).

Публічний фасад модуля `works/application/public.py` (`WorksFacade`):
- `work_for_social(work_id)` — використовується модулем `integrations` (спека 022) для публікації роботи в соцмережі.

## Домен
- `WorkImage` (frozen dataclass): `media_id`, `position`, `url_prefix`, `blur_data_url`, `width`, `height`.
- `Work` (dataclass): `id`, `slug`, `title`, `description`, `is_active`, `images`, `product_ids`, `created_at`, `updated_at`.
- Інваріанти:
  - `title`: не порожній після `strip()`, довжина ≤ 160 (`InvalidWork`);
  - `description`: довжина ≤ 2000 (`InvalidWork`);
  - `images`: від 1 до 10 елементів (`InvalidWork`);
  - `product_ids`: до 20 унікальних UUID (`InvalidWork`).
- Помилки (`works/domain/errors.py`):
  - `InvalidWork` (`code = "invalid_work"`, 422);
  - `WorkNotFound` (`code = "work_not_found"`, 404);
  - `UnknownWorkMedia` (`code = "unknown_media_assets"`, 422);
  - `UnknownWorkProducts` (`code = "unknown_products"`, 422).

## Модель даних
Міграція `0011_our_works` (down_revision `0010`, оборотна, сумісна зі старим кодом).

| Таблиця | Колонки (тип, обмеження) |
| --- | --- |
| `works_items` | `id` (UUID PK), `slug` (VARCHAR(140) UNIQUE), `title` (VARCHAR(160)), `description` (TEXT), `is_active` (BOOLEAN), `created_at` (TIMESTAMPTZ), `updated_at` (TIMESTAMPTZ) |
| `works_media` | `work_id` (UUID FK → `works_items.id` CASCADE, PK), `position` (INT, PK, CHECK >= 0), `media_id` (UUID), `url_prefix` (VARCHAR(255)), `blur_data_url` (TEXT), `width` (INT, CHECK > 0), `height` (INT, CHECK > 0) |
| `works_products` | `work_id` (UUID FK → `works_items.id` CASCADE, PK), `product_id` (UUID, PK), `position` (INT, CHECK >= 0) |

## Індекси
| Індекс | Для якого запиту |
| --- | --- |
| `ix_works_items_active_created (is_active, created_at, id)` | `WHERE is_active = true ORDER BY created_at DESC, id DESC` (вітрина `/nashi-roboty` та адмін-фільтр) |
| `ix_works_items_created (created_at, id)` | `ORDER BY created_at DESC, id DESC` (список в адмінці) |
| `ix_works_media_media_id (media_id)` | пошук використання медіа; FK `work_id` покритий PK `(work_id, position)` |
| `ix_works_products_product_id (product_id, work_id)` | вибірка робіт, прив'язаних до конкретного товару (`/tovar/[slug]` і фільтр `product_id`); FK `work_id` покритий PK `(work_id, product_id)` |

FK без індексу немає. `EXPLAIN (ANALYZE, BUFFERS)` не критичний на старті, але вибірки за `is_active` та `product_id` повністю покриті складеними B-Tree індексами.

## Use cases
| Use case | Вхід → вихід | Транзакція / запити |
| --- | --- | --- |
| `CreateWork` | `CreateWorkCommand` → `WorkDTO` | media lookup + catalog lookup + UoW insert (фіксована к-сть запитів) |
| `UpdateWork` | `UpdateWorkCommand` → `WorkDTO` | media/catalog lookup за потреби + UoW update |
| `DeleteWork` | `DeleteWorkCommand` → `None` | UoW delete |
| `GetAdminWork` | `GetWorkCommand` → `WorkDTO` | UoW read + batch product summary |
| `ListAdminWorks` | `ListAdminWorksQuery` → `Page[WorkDTO]` | count + selectinload(media, product_links) + batch product summary (≤ 5 запитів) |
| `ListPublicWorks` | `ListPublicWorksQuery` → `Page[WorkDTO]` | count + selectinload + batch product summary (≤ 5 запитів) |
| `ListWorksByProduct` | `ListWorksByProductQuery` → `list[WorkDTO]` | catalog slug→id + selectinload + batch product summary (≤ 5 запитів) |

## API
| Метод і шлях | Схема запиту → відповіді | Помилки |
| --- | --- | --- |
| `GET /api/v1/works` | `limit`, `offset`, `product_slug?` → `WorkPageOut` | 422 |
| `GET /api/v1/works/by-product/{product_slug}` | `limit?` → `list[WorkOut]` | — (порожній список, якщо товару/робіт немає) |
| `GET /api/v1/admin/works` | `limit`, `offset`, `q?`, `is_active?`, `product_id?` → `WorkPageOut` | 401 |
| `POST /api/v1/admin/works` | `WorkCreateIn` → `201 WorkOut` | 401, 422 |
| `GET /api/v1/admin/works/{work_id}` | — → `WorkOut` | 401, 404 |
| `PATCH /api/v1/admin/works/{work_id}` | `WorkUpdateIn` → `WorkOut` | 401, 404, 422 |
| `DELETE /api/v1/admin/works/{work_id}` | — → `204` | 401, 404 |

Ламаючі зміни контракту: немає.

## Фронтенд
- `shared/api/storefront.ts`: типи `WorkOut`, `WorkProductRefOut`, `WorkPageOut` та методи `worksApi.list`, `worksApi.listByProduct`.
- `shared/api/admin.ts`: адмін-типи та CRUD методи для `/api/v1/admin/works`.
- `widgets/WorkGallerySection.tsx`: клієнтський лайтбокс + серверно передані картки робіт для `/tovar/[slug]` і `/nashi-roboty`.
- `app/(shop)/tovar/[slug]/page.tsx`: серверне завантаження `worksApi.listByProduct(product.slug)` та рендер блоку «Наші роботи».
- `app/(shop)/nashi-roboty/page.tsx`: серверна сторінка галереї «Наші роботи» з пагінацією, canonical, посиланнями на пов'язані товари; посилання у `SiteHeader`, `SiteFooter` та `sitemap.ts`.
- `features/admin/WorksTab.tsx`: вкладка «Наші роботи» в адмінці (створення/редагування, завантаження фото, пошук і прив'язка товарів, інтеграція з кроспостингом зі спеки 022).
- `shared/lib/works.ts` + `shared/lib/__tests__/works.test.ts`: чиста логіка фільтрації, перестановки фото та валідації форми.

## Тести
- Unit: домен `Work` (інваріанти, slug), усі use cases із фейковим UoW (`tests/fakes/works.py`).
- Integration (PostgreSQL, `assert_max_queries`): репозиторій `SqlAlchemyWorkRepository` на 1 і 12 роботах, пошук, фільтр за товаром.
- API: усі публічні й адмін-ендпоінти (401/404/422/201/204).
- Migrations: upgrade/downgrade/upgrade, `alembic check`, `test_foreign_keys_are_indexed`.
- Frontend (Vitest): `shared/lib/__tests__/works.test.ts`.

## Ризики й відкат
Відкат: `alembic downgrade 0010` видаляє три нові таблиці `works_*` без впливу на існуючі дані каталогу чи замовлень.
