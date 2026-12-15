# 020 — План реалізації

Спека: [spec.md](spec.md). План описує **як**; **що і навіщо** — лише в спеці.

## Модуль і межі

Новий модуль `backend/src/ups_kulka/modules/customers` (далі — `customers`).
Він володіє профілем клієнта, згодою, тегами, нотатками, сегментом і власною
проєкцією фактів про замовлення. **Модуль не залежить від `orders`**: напрям
залежності — `orders → customers` (замовлення «має клієнта»), інакше виник би
цикл між контейнерами.

| Хто | Що бере | Через |
| --- | --- | --- |
| `customers` | перевірка адмін-токена | `admin_auth.application.public.AdminAuthFacade` (адаптер `CustomersAdminGuard`, як у `banners`) |
| `orders` | знайти/створити клієнта, записати згоду, повідомити про замовлення, сегменти для 011, видалення | новий `customers.application.public.CustomersFacade` |
| `orders` | фото й теги товарів для історії та уподобань | новий метод `catalog.application.public.CatalogFacade.product_cards(ids)` |
| `orders` | видалення свят клієнта | `customer_events.application.public` (019), метод `delete_by_phone` |

**Зв'язок замовлення ↔ клієнт — за нормалізованим телефоном.** Телефон —
незмінний ключ клієнта (спека, сц. 4), а в `orders_orders` вже є індекс
`(customer_phone, created_at)`. Тому колонка `customer_id` в `orders_orders`
не потрібна, схема `orders` не змінюється.

**Проєкція `customers_orders`.** Щоб рахувати показники й сегменти без читання
таблиць `orders`, `customers` зберігає мінімальний факт про кожне замовлення
(id, дата, сума, скасоване). `orders` надсилає його через фасад після
створення замовлення та після кожної зміни статусу чи телефону. Запис —
upsert за `order_id`, тобто ідемпотентний.

Фасад працює у власній транзакції (окремий UoW). Порядок дій:
`ensure_customer` → коміт замовлення → `record_order`. Якщо `record_order`
впав, замовлення лишається (оформлення не ламаємо), помилка логується. Для
таких випадків є ідемпотентний скрипт `scripts/rebuild_customer_orders.py`, що
перебудовує проєкцію зі всіх замовлень через фасад `orders`.

**Видалення персональних даних** оркеструє use case в `orders`
(`EraseCustomerData`), бо `orders` знає про `customers`, а не навпаки. Кроки:
1. знеособити замовлення за телефоном;
2. видалити свята (019);
3. видалити клієнта; проєкція видаляється каскадом.

Кожен крок ідемпотентний: якщо щось упало посередині, повторний виклик
дороблює решту. HTTP-шлях — `DELETE /api/v1/admin/customers/{id}/personal-data`,
але роутер для нього лежить в `orders`.

**Передумови з 019:**
- `PhoneNumber` уже винесено в `shared/domain/phone.py`;
- є міграція `0010_customer_events`;
- є фасад `customer_events.public` з `delete_by_phone`.

Тому 020 реалізується після бекенд-задач 019.

## Домен

`customers/domain/`:

- `Customer` (сутність) — `id`, `phone: PhoneNumber`, `name`, `instagram`,
  `preferred_channel: ContactChannel | None`, `notes`, `tags: frozenset[CustomerTag]`,
  `consent: MarketingConsent`, `stats: CustomerStats`, `segment: Segment`.
  - `Customer.register(phone, name, now)` — новий клієнт без замовлень.
  - `update_profile(...)` — ім'я не порожнє, ≤ 120; нік ≤ 64, без `@` на
    початку (зрізаємо); нотатки ≤ 2000; ≤ 20 тегів.
  - `give_consent(source, at)` / `revoke_consent(source, at)`. Повторна
    однакова дія не змінює дату.
  - Телефон після створення не змінюється: методу немає.
- `ContactChannel` — `viber | telegram | sms | instagram | call`.
- `ConsentSource` — `site | salon | messenger`.
- `MarketingConsent` (VO) — `granted: bool`, `changed_at`, `source`.
- `CustomerTag` (VO) — обрізаний рядок 1–40 символів у нижньому регістрі.
- `CustomerStats` (VO) — `orders_count`, `ltv_kopecks`, `first_order_on`,
  `last_order_on`; `avg_order_kopecks` = `ltv // count`, або 0, якщо
  замовлень немає.
- `Segment` — `new | repeat | vip | sleeping | lost`. Коди `new`, `repeat`,
  `vip`, `sleeping` такі самі, як зараз в 011, тож контракт 011 лише
  доповнюється кодом `lost` (див. «API»).
- `classify_segments(snapshots, today) -> dict[UUID, Segment]` — чиста функція
  за правилами сценарію 6:
  - втрачений — `> 365` днів з останнього замовлення;
  - засинаючий — `181..365` днів;
  - VIP — серед активних (`≤ 180` днів) клієнтів беремо `ceil(10 %)`, але не
    менше 1, з найбільшою сумою за 365 днів; рівні суми на межі теж VIP;
  - постійний — 2+ замовлення;
  - новий — усе інше, зокрема клієнт без замовлень.
- Помилки:
  - `CustomerNotFound` (`customer_not_found`, 404);
  - `InvalidCustomer` (`invalid_customer`, 422);
  - `InvalidPhone` — з `shared`.

## Модель даних

Міграція `0011_customers` (`down_revision = "0010_customer_events"`),
оборотна. Нові таблиці не ламають старий код, бо він їх не читає.

| Таблиця | Колонки (тип, обмеження) |
| --- | --- |
| `customers_customers` | `id uuid PK`; `phone varchar(13) NOT NULL UNIQUE`; `name varchar(120) NOT NULL`; `instagram varchar(64) NULL`; `preferred_channel varchar(16) NULL`; `notes text NOT NULL DEFAULT ''`; `tags text[] NOT NULL DEFAULT '{}'`; `consent_granted bool NOT NULL DEFAULT false`; `consent_changed_at timestamptz NULL`; `consent_source varchar(16) NULL`; `orders_count int NOT NULL DEFAULT 0`; `ltv_kopecks bigint NOT NULL DEFAULT 0`; `first_order_on date NULL`; `last_order_on date NULL`; `segment varchar(16) NOT NULL DEFAULT 'new'`; `created_at`, `updated_at timestamptz NOT NULL` |
| `customers_orders` | `order_id uuid PK`; `customer_id uuid NOT NULL FK → customers_customers ON DELETE CASCADE`; `ordered_on date NOT NULL` (дата створення за Києвом); `total_kopecks int NOT NULL`; `is_cancelled bool NOT NULL` |
| `customers_segments_state` | `id smallint PK CHECK (id = 1)`; `computed_on date NULL`; `dirty bool NOT NULL DEFAULT true` |

`orders_count`, `ltv_kopecks`, `first_order_on` і `last_order_on` — це кеш
агрегатів із `customers_orders`. Він оновлюється одним
`UPDATE … FROM (SELECT … GROUP BY)` для одного клієнта щоразу, коли
приходить `record_order`; скасовані замовлення не враховуються.

`segment` залежить від дати й від інших клієнтів (через VIP), тому його
перераховують ліниво. Перед кожним читанням списку чи картки use case
перевіряє `customers_segments_state`. Якщо стан `dirty` або `computed_on <
today`, виконується перерахунок:
1. один агрегатний запит;
2. `classify_segments` у Python;
3. один пакетний `UPDATE … FROM (VALUES …)` лише для клієнтів, у яких сегмент
   змінився;
4. скидання стану.

`record_order` ставить `dirty = true`. За ~5–10 тис. клієнтів це < 100 мс і
відбувається не частіше, ніж після зміни даних або раз на день.

**Наповнення в міграції.** Одноразовий SQL у `upgrade` переносить наявні дані:
- `customers_customers`: по одному рядку на кожен телефон з `orders_orders`;
  ім'я беремо з найновішого замовлення (`DISTINCT ON (customer_phone) ORDER BY
  created_at DESC`);
- `customers_orders`: з усіх замовлень;
- агрегати — одним `UPDATE`;
- `segments_state.dirty = true`.

Це єдине місце, де читається таблиця іншого модуля. Це разова міграція даних,
а не код модуля: архітектурні тести її не перевіряють, і це зазначено в
docstring міграції. `downgrade` видаляє три таблиці.

## Індекси

| Індекс | Для якого запиту |
| --- | --- |
| `uq_customers_customers_phone (phone)` UNIQUE | `ensure_customer`: `WHERE phone = ?`, upsert `ON CONFLICT (phone)` |
| `ix_customers_customers_last_order (last_order_on DESC NULLS LAST, id)` | список за замовчуванням: `ORDER BY last_order_on DESC LIMIT/OFFSET` |
| `ix_customers_customers_segment_last (segment, last_order_on DESC NULLS LAST)` | фільтр сегмента + сортування за останнім замовленням |
| `ix_customers_customers_ltv (ltv_kopecks DESC, id)` | сортування за сумою покупок |
| `ix_customers_customers_tags` GIN `(tags)` | фільтр тегу `tags @> ARRAY[?]`; список уживаних тегів |
| `ix_customers_customers_name_trgm` GIN `(name gin_trgm_ops)` | пошук `name ILIKE '%q%'` |
| `ix_customers_customers_phone_trgm` GIN `(phone gin_trgm_ops)` | пошук за частиною номера `phone LIKE '%цифри%'` |
| `ix_customers_customers_instagram_trgm` GIN `(instagram gin_trgm_ops)` | пошук за ніком |
| `ix_customers_orders_customer (customer_id, ordered_on)` | FK; агрегати одного клієнта в `record_order` |
| `ix_customers_orders_ordered_on (ordered_on) INCLUDE (customer_id, total_kopecks, is_cancelled)` | сума за 365 днів для всіх клієнтів під час перерахунку сегментів (index-only scan) |

- `pg_trgm` уже ввімкнено міграцією `0005`.
- Фільтр згоди (`consent_granted`) — булевий із низькою селективністю,
  окремого індексу немає. Його поєднуємо з іншими фільтрами.
- Комбінація «сегмент + сортування за LTV» індексом не покрита свідомо: у
  межах одного сегмента сортується кілька тисяч рядків.

Для запитів `orders` використовуємо наявний індекс
`ix_orders_orders_customer_phone (customer_phone, created_at)`:
- історія клієнта;
- адреси;
- уподобання;
- знеособлення.

Нових індексів в `orders` немає.

`EXPLAIN (ANALYZE, BUFFERS)` на 10 тис. клієнтів і 30 тис. замовлень потрібен
для трьох запитів, результат — у PR:
1. списку з пошуком і фільтром сегмента;
2. агрегату перерахунку сегментів;
3. `customer-insights`.

## Use cases

**`customers`** (кожен адмінський use case спершу викликає guard):

| Use case | Вхід → вихід | Транзакція / запити |
| --- | --- | --- |
| `ListCustomers` | `ListCustomersQuery(q, segment, tag, consent, sort, page)` → `Page[CustomerListItemDTO]` | UoW; 1 (стан) + 1 (сторінка з `count(*) OVER ()`); +3 під час перерахунку |
| `GetCustomer` | `id` → `CustomerCardDTO` | UoW; 1 + 1; +3 під час перерахунку; 404 `customer_not_found` |
| `UpdateCustomer` | `UpdateCustomerCommand(id, name?, instagram?, preferred_channel?, notes?, tags?, consent?)` → `CustomerCardDTO` | UoW; 2 (select, update) |
| `ListCustomerTags` | — → `list[str]` | 1 (`SELECT DISTINCT unnest(tags)`, ≤ 200) |

**`CustomersFacade`** (`customers/application/public.py`) — для `orders`:

| Метод | Що робить | Запити |
| --- | --- | --- |
| `ensure_customer(phone, name, consent_from_site: bool, at) -> UUID` | upsert за телефоном (`ON CONFLICT (phone) DO NOTHING RETURNING` + `SELECT`); ім'я не перезаписує; якщо `consent_from_site` — дає згоду з джерелом `site`, наявну згоду не відкликає | ≤ 3 |
| `record_order(OrderFact)` | upsert проєкції за `order_id`, перерахунок агрегатів клієнта, `dirty = true` | 3 |
| `get_phone(customer_id) -> str \| None` | для видалення | 1 |
| `delete_customer(customer_id)` | видаляє клієнта (проєкцію — каскад) | 1 |
| `segments_by_phone(phones) -> dict[str, str]` | для списку 011 | 1–2 + перерахунок |

**`orders`** (зміни):

| Use case | Зміна | Запити |
| --- | --- | --- |
| `PlaceOrder` | команда отримує `marketing_consent: bool = False`; перед збереженням — `ensure_customer`, після коміту — `record_order` | +4…6 через фасад |
| `CreateAdminOrder` | `ensure_customer` (без згоди) + `record_order` | те саме |
| `UpdateAdminOrder` | нове поле `phone`. Якщо телефон змінився — `ensure_customer(новий)` і `record_order` з новим `customer_id`; upsert переносить рядок проєкції, а агрегати перераховуються для старого й нового клієнта. Якщо змінився статус — `record_order` | +3…6 |
| `ListAdminOrders` | новий фільтр `phone` (точний, нормалізований); позиції отримують `image_url` з `catalog.product_cards` | +1 пакетний виклик каталогу |
| `GetCustomerInsights` (новий) | `phone` → адреси (`DISTINCT ON (delivery_address)` за `created_at DESC`, лише `taxi`, ≤ 3) + топ-3 кольорів і приводів за кількістю одиниць (позиції клієнта + `catalog.product_cards`) | 2 + 1 каталог |
| `GetRepeatDraft` (новий) | `number` → клієнт, спосіб отримання, адреса, позиції з поточною ціною, `skipped: list[str]` для неактивних/видалених | 1–2 + 1 каталог |
| `EraseCustomerData` (новий) | `customer_id` → `get_phone`; `UPDATE orders_orders SET customer_name = 'Видалено', customer_phone = '', delivery_address = NULL, comment = '', internal_note = ''`; `UPDATE orders_status_history SET note = ''` для цих замовлень; `customer_events.delete_by_phone`; `delete_customer` | 2 + фасади |

Після знеособлення в замовлення лишається порожній телефон. Список клієнтів
011 пропускає замовлення з порожнім телефоном, щоб видалені клієнти не злилися
в одного. Агрегати виручки 011 від цього не змінюються.

**`catalog`:** `CatalogFacade.product_cards(ids) -> dict[UUID, ProductCard]` —
назва, головне фото, теги груп `color` і `occasion`. Один пакетний запит із
`selectinload`.

## API

Усі `/api/v1/admin/*` без токена → 401 `unauthorized`.

| Метод і шлях | Схема запиту → відповіді | Помилки |
| --- | --- | --- |
| `GET /api/v1/admin/customers` | `q`, `segment`, `tag`, `consent: bool`, `sort=last_order\|ltv`, `limit ≤ 100`, `offset` → `CustomerListOut {items, total, limit, offset}` | 422 `invalid_page` |
| `GET /api/v1/admin/customers/tags` | → `list[str]` | — |
| `GET /api/v1/admin/customers/{id}` | → `CustomerCardOut` (контакт, згода, теги, нотатки, показники, сегмент) | 404 `customer_not_found` |
| `PATCH /api/v1/admin/customers/{id}` | `CustomerUpdateIn` (`extra="forbid"`: поле `phone` → 422) → `CustomerCardOut` | 404, 422 `invalid_customer` |
| `DELETE /api/v1/admin/customers/{id}/personal-data` | → 204 (роутер у `orders`) | 404 |
| `GET /api/v1/admin/orders?phone=…` | новий query-параметр; `items[].image_url` (nullable) | 422 `invalid_phone` |
| `GET /api/v1/admin/orders/customer-insights?phone=…` | → `{addresses[], favorite_colors[], favorite_occasions[]}` (тег: `slug`, `name`, `units`) | 422 `invalid_phone` |
| `GET /api/v1/admin/orders/{number}/repeat-draft` | → `RepeatDraftOut` (ті самі поля, що й `POST /admin/orders`, + `skipped[]`) | 404 `order_not_found` |
| `PATCH /api/v1/admin/orders/{number}` | нове необов'язкове поле `phone` | 422 `invalid_phone` |
| `POST /api/v1/orders` | нове необов'язкове поле `marketing_consent: bool = false` | — |
| `GET /api/v1/admin/analytics/customers` | `segment` отримує нове значення `lost`; значення беруться з `customers` | — |

Свята клієнта в картці фронтенд бере з
`GET /api/v1/admin/customer-events?q=<телефон>` (019). Так у `customers` не
з'являється залежність від `customer_events`.

**Контракт змінюється, але без ламань.** Додаються лише нові ендпоінти,
необов'язкові поля й нове значення `lost`. Коди `new`, `repeat`, `vip` і
`sleeping` лишаються, хоча правила їх обчислення змінено за рішенням власника
(спека, «Прийняті рішення»). Після змін — `make openapi` і оновлення типів у
`frontend/src/shared/api/admin.ts` і `storefront.ts`.

## Фронтенд

- **`shared/api/admin.ts`:**
  - типи `Customer*` і `CustomerInsights`, `RepeatDraft`;
  - `segment` у CRM-типах доповнюється `"lost"`;
  - методи `listCustomers`, `getCustomer`, `updateCustomer`, `listCustomerTags`,
    `eraseCustomerData`, `getCustomerInsights`, `getRepeatDraft`;
  - `listOrders` отримує параметр `phone`.
- **`shared/api/storefront.ts`:** `marketing_consent` у запиті оформлення.
- **`shared/lib/customers.ts`** (чиста логіка + Vitest у
  `shared/lib/__tests__/customers.test.ts`):
  - підписи сегментів і каналів українською;
  - посилання `tel:`, `viber://chat?number=%2B380…`, `https://t.me/+380…`;
  - нормалізація введеного телефону для пошуку;
  - збирання заготовки «Повторити замовлення» у стан форми ручного
    замовлення.
- **`features/admin/CustomersTab.tsx`** (`"use client"`) — нова вкладка
  «Клієнти»: пошук, чипи сегментів і тегів, перемикач згоди, сортування,
  пагінація «Показати ще».
- **`features/admin/CustomerCard.tsx`** — повноекранна панель на мобільному.
  Чотири запити йдуть паралельно: картка, `orders?phone=`, `customer-insights`,
  `customer-events?q=`.
  - Швидкі дії в липкій панелі, кнопки ≥ 40 px.
  - Секції згортаються.
  - Видалення — з підтвердженням (власний діалог, не `window.confirm`).
  - Тривалі операції: спінер, оверлей і снекбар за 007, сц. 4.
- **`OrdersSalonTab`:**
  - ім'я клієнта в картці замовлення стає посиланням на картку клієнта;
  - кнопка «Повторити замовлення» відкриває форму ручного замовлення з
    `repeat-draft`;
  - телефон у формі редагування замовлення можна змінити.
- **`features/checkout`:** чекбокс згоди, за замовчуванням не відмічений, текст
  дослівно зі спеки, «політикою конфіденційності» — посилання.
- **`app/(shop)/polityka-konfidentsiinosti/page.tsx`:**
  - Server Component, статичний текст за шаблоном у `shared/config/privacy.ts`;
  - реквізити — плейсхолдери, які власник замінює до публікації;
  - є `title` і canonical;
  - посилання в підвалі (`widgets`).

## Тести

- **Unit** (`tests/unit/customers/`):
  - `classify_segments`: межі 180/181 і 365/366 днів; VIP за 1, 10 і 11
    активних клієнтів; рівні суми на межі; лише скасовані замовлення → `new`;
  - `Customer`: згода (надати, відкликати, повтор без зміни дати), валідація
    профілю, теги;
  - use cases з фейками в `tests/fakes/customers.py`: 401, 404, лінивий
    перерахунок (`dirty`, зміна дня);
  - `orders` з фейковим `CustomersFacade`:
    - `PlaceOrder` викликає `ensure_customer` зі згодою;
    - збій `record_order` не ламає оформлення;
    - зміна телефону переносить замовлення до іншого клієнта;
    - `EraseCustomerData` викликає кроки по порядку й ідемпотентний;
    - `GetRepeatDraft` пропускає неактивні товари.
- **Integration** (PostgreSQL):
  - репозиторій `customers`: upsert за телефоном (три формати введення → один
    клієнт), агрегати без скасованих, теги, пошук за частиною номера, ніком і
    ім'ям;
  - `assert_max_queries`: `ListCustomers` і `GetCustomer` — 2 запити на 1 і на
    15 клієнтах, коли стан свіжий; 5 — під час перерахунку;
    `GetCustomerInsights` ≤ 4; `ListAdminOrders` — не більше, ніж раніше, + 1;
  - знеособлення: після нього в замовленнях немає імені, телефону й адреси, а
    `sales_overview` за період повертає ту саму виручку.
- **Migrations:** `0011` застосовується з нуля й відкочується; наповнення на
  фікстурі: кількість клієнтів = кількість різних телефонів, ім'я — з
  найновішого замовлення; `test_foreign_keys_are_indexed` зелений.
- **API:**
  - усі нові ендпоінти: 401, 404, 422 (`phone` у PATCH клієнта, недопустимий
    канал);
  - `POST /orders` з `marketing_consent=true` → у клієнта є згода з джерелом
    `site`;
  - повторне замовлення без галочки згоду не знімає.
- **Architecture:** тести шарів зелені; `customers` не імпортує `orders`.
- **Frontend (Vitest):** `shared/lib/customers.ts` — посилання, підписи,
  нормалізація пошуку, заготовка повтору.

## Ризики й відкат

- **Розсинхрон проєкції**, якщо `record_order` упав після коміту замовлення.
  Збій логується, а `scripts/rebuild_customer_orders.py` відновлює проєкцію
  ідемпотентно. Повноцінний outbox — у 021.
- **Дві транзакції в `PlaceOrder`.** Якщо `ensure_customer` пройшов, а
  замовлення впало, лишається клієнт без замовлень (сегмент `new`). Це
  прийнятно, а в списку такого клієнта видно за 0 замовлень.
- **Зміна правил сегментів 011** змінює цифри в наявному звіті. Це очікувано за
  рішенням власника; у PR — порівняння «до/після» на копії бази.
- **Відкат:**
  - `alembic downgrade` на `0010` видаляє таблиці `customers`;
  - нові поля API необов'язкові, тож старий фронтенд працює й без них;
  - у `orders` і `catalog` прибираємо виклики фасаду й нові методи;
  - знеособлення незворотне за задумом.
