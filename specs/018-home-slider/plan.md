# 018 — План реалізації

## Модуль
Той самий `ups_kulka.modules.banners` (hero головної — одна предметна область):
нова сутність `HomeSlide` (`domain/slides.py`), репозиторій `slides` у тому ж UoW.
Фото — лише через `MediaFacade` (без FK).

## Модель даних (міграція `0009_banner_slides`, оборотна)
`banners_slides`: `id` uuid PK, `eyebrow` (40), `headline` (120), `subtitle` (300),
`cta_label` (40), `cta_url` (255), `media_id` uuid NOT NULL, `media_mobile_id`,
`image_alt` (255), `tone` (CHECK: blush/lavender/peach/sky/cream), `position` int,
`is_active` bool, `created_at`, `updated_at`.

## Індекси
| Індекс | Запит |
| --- | --- |
| `ix_banners_slides_active_position (is_active, position)` | вітрина: `WHERE is_active ORDER BY position LIMIT 8` |
| `ix_banners_slides_position (position)` | адмінка: `ORDER BY position, id` з пагінацією |

FK немає. Таблиця крихітна (одиниці рядків), `EXPLAIN` не потрібен.

## Use cases
`GetHomeSlides` (вітрина), `ListSlides`, `CreateSlide` (у кінець: `max(position)+1`),
`UpdateSlide` (PATCH, зокрема `is_active`), `ReorderSlides` (один `UPDATE ... CASE`),
`DeleteSlide`. Перевірка фото — пакетно через `MediaLookup`.

## API
- `GET /api/v1/storefront/home-slides` (`no-store`).
- `GET|POST /api/v1/admin/slides`, `PATCH|DELETE /api/v1/admin/slides/{id}`,
  `POST /api/v1/admin/slides/reorder` `{ids: [...]}`.

## Фронтенд
- `widgets/hero/HeroSlider.tsx` (client): шари слайдів у одній grid-клітинці
  (висота = найвищий слайд, без стрибків), crossfade + м'який zoom фото, вкладки з
  надписами й прогресом автопрокрутки (десктоп), крапки (мобільний), стрілки, свайп.
- `shared/lib/slides.ts`: тони, `parseAccent()` для `*акценту*`, святкова кампанія →
  перший слайд (`campaignToSlide`).
- Шрифт-акцент Cormorant Garamond italic (кирилиця) — лише для виділених слів.
- Адмінка: вкладка «Банери» → перемикач «Слайдер | Святкові»; `SlidesTab.tsx`.

## Наповнення
`scripts/seed_home_slides.py` — 5 стартових слайдів із фото старого сайту
(`oops.kylka.shop/img/t2…t6.jpg`), ідемпотентно (лише якщо слайдів ще немає).
