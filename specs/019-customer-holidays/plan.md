# 019 — План реалізації

Спека: [spec.md](spec.md). План описує **як**; **що і навіщо** — лише в спеці.

## Модуль і межі
Новий модуль `backend/src/ups_kulka/modules/customer_events` (далі — `customer_events`).
Він не читає таблиці `orders`, `catalog` чи `media` й не залежить від них.

- Залежність лише від `admin_auth.application.public: AdminAuthFacade` для перевірки
  токена (адаптер `CustomerEventsAdminGuard`, як у `banners`).
- Джерело замовлення зберігається **знімком**: `source_order_id`,
  `source_order_number`, `source_order_total_kopecks`, `source_items_summary`.
  FK на `orders_orders` немає — це важливо для ізоляції модулів.
- Авто-підказки річниць (011) не переносяться в цей модуль. Фронтенд бере їх із
  наявного `GET /api/v1/admin/analytics/anniversaries` і складає з явними подіями
  на клієнті. Це не створює нової залежності між модулями.

Підготовчий рефакторинг: `PhoneNumber` та `InvalidPhone` переїжджають у
`shared/domain/phone.py`, щоб і `orders`, і `customer_events` мали одне правило
нормалізації телефону. `orders.domain.entities` і `orders.domain.errors` реекспортують `PhoneNumber`
та `InvalidPhone`, тому наявні імпорти й тести не ламаються.

## Домен
`customer_events/domain/entities.py`:

- `EventType(StrEnum)`: `birthday_child`, `birthday_adult`, `holiday`, `other`.
- `EventAction(StrEnum)`: `new`, `contacted`, `ordered`, `skipped`.
- `CustomerEvent` (dataclass):
  - `id: UUID`, `customer_name`, `customer_phone: PhoneNumber`,
    `event_type`, `title`, `event_date: date`, `repeats_yearly: bool`,
    `reminder_days: int`, `note`, `consent_confirmed_at: datetime | None`,
    `source_order_id: UUID | None`, `source_order_number: int | None`,
    `source_order_total_kopecks: int | None`, `source_items_summary`,
    `last_action: EventAction | None`, `last_action_for: date | None`,
    `last_action_at: datetime | None`, `created_at`, `updated_at`.
  - `create(...)`: валідація, нормалізація телефону, перевірка згоди для
    `birthday_child`, обчислення `event_month`/`event_day`.
  - `update(...)`: ті самі інваріанти; зміна дати перераховує місяць/день.
  - `record_action(action, *, occurrence_date, now)`: зберігає дію лише для
    конкретного наступу; `new` очищає позначку.
  - `occurrence_status(next_occurrence)`: `last_action`, якщо
    `last_action_for == next_occurrence`, інакше `new`.
- `next_occurrence(event_date, *, repeats_yearly, today) -> date | None`:
  - одноразова подія: `event_date`, якщо вона не в минулому, інакше `None`;
  - щорічна: найближчий місяць/день у `today.year` або `today.year + 1`;
  - 29 лютого → 28 лютого в невисокосний рік;
  - `days_until = (next_occurrence - today).days`.
- `is_due(days_until, reminder_days)`: `0 <= days_until <= reminder_days`.

Доменні помилки (`domain/errors.py`):
- `CustomerEventNotFound` → `customer_event_not_found`;
- `InvalidCustomerEvent` → `invalid_customer_event`;
- `ConsentRequired` → `consent_required`;
- `InvalidEventAction` → `invalid_event_action`;
- `InvalidReminderDays` → `invalid_reminder_days`.

## Модель даних
Міграція `0010_customer_events`, оборотна (`downgrade` видаляє таблицю).
Таблиця `customer_events`:

| Колонка | Тип / обмеження |
| --- | --- |
| `id` | `uuid`, PK |
| `customer_name` | `varchar(120)`, NOT NULL |
| `customer_phone` | `varchar(13)`, NOT NULL, формат `+380XXXXXXXXX` |
| `event_type` | `varchar(24)`, NOT NULL, CHECK `IN ('birthday_child','birthday_adult','holiday','other')` |
| `title` | `varchar(160)`, NOT NULL |
| `event_date` | `date`, NOT NULL |
| `event_month` | `smallint`, NOT NULL, CHECK `1..12` |
| `event_day` | `smallint`, NOT NULL, CHECK `1..31` |
| `repeats_yearly` | `boolean`, NOT NULL, default `true` |
| `reminder_days` | `smallint`, NOT NULL, default `7`, CHECK `IN (3, 7, 14, 30)` |
| `note` | `text`, NOT NULL, default `''` |
| `consent_confirmed_at` | `timestamptz`, NULL |
| `source_order_id` | `uuid`, NULL (без FK — інший модуль) |
| `source_order_number` | `integer`, NULL |
| `source_order_total_kopecks` | `integer`, NULL, CHECK `>= 0` |
| `source_items_summary` | `varchar(500)`, NOT NULL, default `''` |
| `last_action` | `varchar(16)`, NULL, CHECK `IN ('contacted','ordered','skipped')` |
| `last_action_for` | `date`, NULL — для якого наступу дія |
| `last_action_at` | `timestamptz`, NULL |
| `created_at` | `timestamptz`, NOT NULL |
| `updated_at` | `timestamptz`, NOT NULL |

`event_month`/`event_day` — похідні від `event_date`, зберігаються для індексу й
фільтра за місяцем. `last_action` не має значення `new`: «нове» — це `NULL` або
`last_action_for != next_occurrence`.

## Індекси
`pg_trgm` уже створений міграцією 0005; 0010 лише додає індекси.

| Індекс | Для якого запиту |
| --- | --- |
| `ix_customer_events_phone_date (customer_phone, event_date)` | пошук подій клієнта, перевірка дублю за телефоном |
| `ix_customer_events_event_date (event_date)` | одноразові події у вікні `upcoming`, сортування |
| `ix_customer_events_recurring (repeats_yearly, event_month, event_day)` | вибірка щорічних подій для обчислення наступу |
| `ix_customer_events_type_date (event_type, event_date)` | фільтр за типом + датою |
| `ix_customer_events_source_order (source_order_id)` | «чи вже є свято для цього замовлення» |
| `ix_customer_events_name_trgm` (GIN, `customer_name gin_trgm_ops`) | пошук `q` за імʼям |
| `ix_customer_events_title_trgm` (GIN, `title gin_trgm_ops`) | пошук `q` за назвою |
| `ix_customer_events_phone_trgm` (GIN, `customer_phone gin_trgm_ops`) | пошук `q` за телефоном |

FK немає, тому тест `test_foreign_keys_are_indexed` нових вимог не додає.
`EXPLAIN (ANALYZE, BUFFERS)` перевіряємо для `ListCustomerEvents` з `q` і
`ListUpcomingCustomerEvents` на 10 000 подій: очікуємо GIN/Bitmap Index Scan для
пошуку та Index Scan для `event_date`; повного Seq Scan по великій таблиці бути
не повинно.

## Запити та контроль N+1
| Use case | Запити |
| --- | --- |
| `CreateCustomerEvent` | 1 `INSERT` |
| `UpdateCustomerEvent` | 1 `SELECT` + 1 `UPDATE` |
| `DeleteCustomerEvent` | 1 `SELECT` + 1 `DELETE` |
| `ListCustomerEvents` | 1 `COUNT` + 1 `SELECT ... LIMIT/OFFSET` |
| `ListUpcomingCustomerEvents` | 1 `SELECT` одноразових у вікні + 1 `SELECT` щорічних; обчислення наступу в Python |
| `RecordCustomerEventAction` | 1 `SELECT` + 1 `UPDATE` |

`ListUpcomingCustomerEvents` не робить запитів у циклі й не звертається до
`orders`: джерело замовлення вже в знімку. Щорічних подій очікуємо до 10 000;
якщо колись стане більше — окрема колонка `next_occurrence_date` і нічний
перерахунок (поза цим зрізом). Список повертає не більше 100 позицій.

`ListCustomerEvents` фільтри:
- `type` — точний `event_type`;
- `month` — `event_month`, 1..12;
- `q` — `customer_name ILIKE`, `customer_phone ILIKE` або `title ILIKE`;
- `source_order_id` — точний збіг (для картки замовлення);
- `limit` 1..100, `offset >= 0`.

## Use cases
| Use case | Вхід → вихід | Особливості |
| --- | --- | --- |
| `CreateCustomerEvent` | `CreateCustomerEventCommand` → `CustomerEventDTO` | auth, валідація, згода для дитини, знімок замовлення |
| `UpdateCustomerEvent` | `UpdateCustomerEventCommand` → `CustomerEventDTO` | auth, пошук за id, перевірка інваріантів |
| `DeleteCustomerEvent` | `DeleteCustomerEventCommand` → `None` | auth, 404, повне видалення |
| `ListCustomerEvents` | `ListCustomerEventsQuery` → `Page[CustomerEventDTO]` | auth, пагінація, фільтри |
| `ListUpcomingCustomerEvents` | `ListUpcomingEventsQuery` → `list[UpcomingCustomerEventDTO]` | auth, `days` 1..90, обчислення наступу |
| `RecordCustomerEventAction` | `RecordEventActionCommand` → `CustomerEventDTO` | auth, дія для поточного наступу |

Порти — `CustomerEventRepository`, `CustomerEventsUnitOfWorkFactory`,
`CustomerEventsAdminGuard` у `application/ports.py`. UoW — `SqlAlchemyCustomerEventsUnitOfWork`.

## API
Усі під `/api/v1/admin/customer-events`, тег `admin-customer-events`, захист
`Authorization: Bearer <token>`.

| Метод і шлях | Запит → відповідь | Помилки |
| --- | --- | --- |
| `POST /api/v1/admin/customer-events` | `CustomerEventCreateIn` → `201 CustomerEventOut` | 401, 422 `invalid_phone` / `consent_required` / `invalid_customer_event` |
| `GET /api/v1/admin/customer-events` | `q, type, month, source_order_id, limit, offset` → `CustomerEventPageOut` | 401, 422 |
| `GET /api/v1/admin/customer-events/upcoming` | `days` (1..90, default 30), `limit` (1..100) → `list[UpcomingCustomerEventOut]` | 401, 422 |
| `PATCH /api/v1/admin/customer-events/{event_id}` | `CustomerEventUpdateIn` → `CustomerEventOut` | 401, 404, 422 |
| `DELETE /api/v1/admin/customer-events/{event_id}` | — → `204` | 401, 404 |
| `POST /api/v1/admin/customer-events/{event_id}/action` | `CustomerEventActionIn` → `CustomerEventOut` | 401, 404, 422 `invalid_event_action` |

`CustomerEventOut` містить `next_occurrence`, `days_until`, `is_due`, `status`
(поточний наступ) та `source_*`. Для одноразової минулої події
`next_occurrence`/`days_until` — `null`, `status` — остання дія або `new`.

Роутер тонкий: один use case на endpoint, без `if`/SQL. `GET /upcoming`
оголошується **до** `GET /{event_id}` (його окремо не буде, але порядок
фіксуємо, щоб уникнути конфлікту з `action`).

## Фронтенд
- `shared/api/admin.ts`: типи `CustomerEventType`, `CustomerEventStatus`,
  `CustomerEventOut`, `CustomerEventPageOut`, `UpcomingCustomerEventOut`,
  `CreateCustomerEventInput`, `UpdateCustomerEventInput`; методи
  `listCustomerEvents`, `listUpcomingCustomerEvents`, `createCustomerEvent`,
  `updateCustomerEvent`, `deleteCustomerEvent`, `recordCustomerEventAction`.
- `features/admin/CustomerEventModal.tsx`:
  - режими `create` / `edit`;
  - для create з замовлення підставляє `customer_name`, `customer_phone`,
    `event_date` (дата доставки або сьогодні), `source_order_*`;
  - для create з підказки підставляє телефон, дату, номер/суму/склад;
  - поля: тип (4 кнопки), назва, дата, «щороку», нагадування (3/7/14/30),
    нотатка, контакти, чекбокс згоди для `birthday_child`;
  - збереження через `useAdminFeedback().run`, після успіху — `onSaved`.
- `features/admin/CustomerEventsPanel.tsx`:
  - завантажує `listUpcomingCustomerEvents(30)` і `getAnniversaries(30)`
    паралельно;
  - показує блок «Найближчі свята» (групи `0–7`, `8–14`, `15–30` днів) і
    окремий блок «Підказки з минулих замовлень»;
  - підказки фільтруються на клієнті: не показуємо, якщо в upcoming уже є
    подія з тим самим телефоном і місяцем/днем;
  - картка: дата, днів, назва, тип, контакт, джерело замовлення, стан, кнопки
    Viber/Telegram, «Звʼязалися», «Замовили», «Пропустити», редагувати, видалити;
  - фільтри `Усі / ДН дітей / ДН дорослих / Свята / Інше`, пошук, перемикач
    «Найближчі 30 днів / Усі».
- `features/admin/OrdersSalonTab.tsx`: кнопка «🎂 Свято» на картці замовлення
  відкриває `CustomerEventModal`; після збереження — снекбар, без перезагрузки
  сторінки.
- `features/admin/AnalyticsMarketingTab.tsx`: підвкладка `anniversaries`
  перейменовується на «🎂 Свята» і рендерить `CustomerEventsPanel`; старий
  inline-радар річниць видаляється, а його логіка переїжджає в блок підказок.
  Окремої 7-ї кнопки в нижній навігації немає — на 360 px вона тісна.
- `shared/lib/customerEvents.ts`: чисті `groupUpcomingEvents`, `formatDaysUntil`,
  `buildGreetingText`, `eventTypeLabel`; Vitest у
  `shared/lib/__tests__/customerEvents.test.ts`.
- Мобільні вимоги: картки без горизонтального скролу, кнопки ≥ 40 px, модалка
  скролиться, `input type="date"` і `select` нативні.

## Тести
- **Unit (domain):** `next_occurrence` для звичайної дати, 29 лютого, сьогодні,
  кінця року; `is_due`; валідація телефону, назви, `reminder_days`, згоди;
  `record_action` і скидання статусу на наступний рік.
- **Unit (use cases):** створення/оновлення/видалення/список/upcoming/дія з
  фейковим репозиторієм; 401 без токена; 404; consent.
- **Integration (PostgreSQL):** репозиторій create/list/upcoming/action;
  `assert_max_queries(2)` для списку й upcoming на 1 і 10+ подіях; міграція
  `upgrade → downgrade → upgrade`; `alembic check`; індекси.
- **API:** 401 для всіх методів; CRUD; 422 `invalid_phone`, `consent_required`,
  `invalid_customer_event`; `action`; `upcoming` сортування й межі вікна.
- **Frontend:** Vitest для групування/текстів; `typecheck`, `test`, `build`.

## Відхилення під час реалізації
- Міграція має revision id `0010` (файл `0010_customer_events.py`), як і решта
  міграцій проєкту.
- `event_month` / `event_day` у домені — властивості, похідні від `event_date`;
  у таблиці вони зберігаються, як і планувалось.
- Список `GET /customer-events` упорядкований за календарем: місяць, день, назва.
- Пошук `q` за телефоном іде за цифрами запиту (від 3 цифр, `LIKE '%цифри%'` по
  `customer_phone` із trigram-індексом), тому `093 111` знаходить `+380931112233`.
- `upcoming` повертає той самий `CustomerEventDTO`, що й список (окремого
  `UpcomingCustomerEventDTO` немає). Щорічні події вибираються за місяцями
  вікна (`event_month IN (...)`), наступ обчислюється в Python — 2 запити.
- Додано публічний фасад `customer_events.application.public.CustomerEventsFacade`
  з `delete_by_phone` — його потребує видалення персональних даних у
  [020-customers](../020-customers/plan.md).
- Use cases отримують `clock` (за замовчуванням `datetime.now(UTC)`); «сьогодні»
  рахується за `Europe/Kyiv`.

## Ризики й відкат
- Ризик: менеджер створить подію з неправильною датою. Помʼякшуємо: дата
  підставляється із замовлення, у картці видно минулорічне замовлення, є
  редагування.
- Ризик: дублі з авто-радаром. Помʼякшуємо: підказки окремим блоком,
  фільтрація за телефоном + місяцем/днем, явна подія має пріоритет.
- Ризик: персональні дані дитини. Помʼякшуємо: лише імʼя + дата, обовʼязкова
  згода, лише адмін, повне видалення.
- Відкат: міграція `0010` має робочий `downgrade` (drop table/indexes). Старі
  таблиці не змінюються, публічні сторінки не зачіпаються. Якщо відкотити код,
  адмінська вкладка перестане показувати свята, решта адмінки працює.
