# 020 — Задачі

Порядок — за `backend/AGENTS.md` («Додавання нової функції»). Кожна задача —
маленький крок, після якого `make check` зелений. Познач `[x]` у тому ж коміті,
де задачу зроблено. У дужках — критерій приймання зі `spec.md`, який закриває задача.

**Передумова:** бекенд-задачі 019 виконані — `shared/domain/phone.py`,
міграція `0010_customer_events`, фасад `customer_events.application.public`
з `delete_by_phone` (див. `plan.md`, «Модуль і межі»).

Критерії приймання (КП) — у порядку `spec.md`:
КП1 прив'язка за телефоном · КП2 ім'я не перезаписується · КП3 міграція й
наповнення · КП4 список: 401, пошук, фільтри, сортування, пагінація · КП5
фіксована кількість запитів · КП6 показники без скасованих · КП7 нульові
показники · КП8 три адреси · КП9 уподобання · КП10 редагування, телефон і канал
→ 422 · КП11 згода з датою й джерелом · КП12 межі сегментів · КП13 чекбокс
згоди · КП14 сторінка політики · КП15 «Повторити замовлення» · КП16 видалення
персональних даних · КП17 360 px · КП18 зелені перевірки й `openapi.json`.

## Бекенд

- [ ] Домен `customers`: `Segment`, `CustomerSnapshot`, `classify_segments` у
      `modules/customers/domain/segments.py` + unit-тести
      `tests/unit/customers/test_segments.py`: межі 180/181 і 365/366 днів,
      VIP за 1, 10, 11 активних, рівні суми на межі 10 %, лише скасовані →
      `new` (КП12).
- [ ] Домен `customers`: `Customer`, `CustomerStats`, `MarketingConsent`,
      `ContactChannel`, `ConsentSource`, `CustomerTag`, помилки
      `CustomerNotFound`, `InvalidCustomer` у `domain/entities.py`,
      `domain/errors.py` + unit-тести: `register`, `update_profile`
      (довжини, `@` у ніку, ≤ 20 тегів), згода надати/відкликати/повтор без
      зміни дати, `avg_order_kopecks` = 0 без замовлень (КП7, КП10, КП11).
- [ ] Порти й DTO `customers`: `CustomerRepository`, `CustomersUnitOfWork`,
      `CustomersAdminGuard`, `OrderFact`, `CustomerListItemDTO`,
      `CustomerCardDTO` у `application/ports.py`, `application/dto.py`;
      фейки `tests/fakes/customers.py`.
- [ ] Use cases `ListCustomers`, `GetCustomer`, `UpdateCustomer`,
      `ListCustomerTags` з лінивим перерахунком сегментів
      (`application/use_cases/`) + unit-тести з фейками: 401 без токена,
      404 `customer_not_found`, перерахунок при `dirty` і при зміні дня, без
      перерахунку при свіжому стані (КП4, КП10, КП11).
- [ ] `CustomersFacade` у `application/public.py`: `ensure_customer`,
      `record_order`, `get_phone`, `delete_customer`, `segments_by_phone` +
      unit-тести: новий клієнт, наявний клієнт без зміни імені, згода
      `site` лише при `consent_from_site=True` і без відкликання наявної,
      `record_order` ставить `dirty` (КП1, КП2, КП13).
- [ ] Таблиці `customers_customers`, `customers_orders`,
      `customers_segments_state` (`infrastructure/tables.py`) і міграція
      `0011_customers` з індексами з `plan.md` та наповненням з
      `orders_orders`; тест у `tests/migrations/`: застосування з нуля,
      downgrade, на фікстурі кількість клієнтів = кількість різних
      телефонів, ім'я — з найновішого замовлення, агрегати без скасованих;
      `test_foreign_keys_are_indexed` і `alembic check` зелені (КП3, КП6).
- [ ] Репозиторій `customers` (`infrastructure/repositories.py`,
      `mappers.py`, `uow.py`): upsert за телефоном, перерахунок агрегатів
      одного клієнта, список з фільтрами/пошуком/сортуванням і
      `count(*) OVER ()`, перерахунок сегментів одним агрегатом і пакетним
      `UPDATE … FROM (VALUES …)`, теги + інтеграційні тести на PostgreSQL:
      три формати телефону → один клієнт, пошук за частиною номера, ніком,
      ім'ям, фільтри сегмента/тегу/згоди, сортування `last_order` і `ltv`,
      показники без скасованих, нулі для клієнта без замовлень;
      `assert_max_queries`: список і картка — 2 запити на 1 і 15 клієнтах при
      свіжому стані, 5 — під час перерахунку (КП1, КП4, КП5, КП6, КП7).
- [ ] Схеми, роутер, DI `customers`: `presentation/schemas.py`
      (`CustomerUpdateIn` з `extra="forbid"`), `presentation/router.py`,
      `container.py`, реєстрація в `ups_kulka/container.py` і `main.py` +
      API-тести: 401 на всіх ендпоінтах, 404, PATCH з `phone` → 422,
      недопустимий канал → 422 `invalid_customer`, зміна згоди повертає
      дату й джерело, `limit` > 100 → 422 (КП4, КП10, КП11).
- [ ] `CatalogFacade.product_cards(ids)` (`catalog/application/public.py`,
      репозиторій каталогу) + інтеграційний тест: назва, головне фото, теги
      `color`/`occasion`, один пакетний запит на 1 і 10+ товарах.
- [ ] `orders`: порт `CustomerDirectory` і адаптер над `CustomersFacade`,
      підключення в `orders/container.py` і кореневому `container.py`;
      `PlaceOrder` (поле `marketing_consent`) і `CreateAdminOrder` викликають
      `ensure_customer` і після коміту `record_order`; збій `record_order`
      логується й не ламає оформлення + unit-тести з фейком і API-тест
      `POST /api/v1/orders` з `marketing_consent=true` → згода `site`,
      повторне замовлення без галочки згоду не знімає, ім'я клієнта не
      змінюється (КП1, КП2, КП13).
- [ ] `orders`: `UpdateAdminOrder` — нове поле `phone` (перенос замовлення до
      іншого клієнта), `record_order` при зміні статусу; схеми PATCH +
      unit-тести й API-тест: скасування зменшує кількість і LTV клієнта,
      зміна телефону переносить замовлення, невалідний телефон → 422
      `invalid_phone` (КП1, КП6).
- [ ] `orders`: фільтр `phone` і `items[].image_url` у
      `GET /api/v1/admin/orders` + інтеграційний тест: лише замовлення
      клієнта, від нових до старих; `assert_max_queries` — не більше, ніж
      раніше, + 1 на 1 і 10+ замовленнях.
- [ ] `orders`: `GetCustomerInsights` і
      `GET /api/v1/admin/orders/customer-insights?phone=` + інтеграційні
      тести: до трьох останніх різних адрес таксі від нових до старих,
      топ-3 кольорів і приводів за одиницями, порожні списки без тегів,
      ≤ 4 запити на 1 і 10+ замовленнях (КП8, КП9).
- [ ] `orders`: `GetRepeatDraft` і
      `GET /api/v1/admin/orders/{number}/repeat-draft` + unit-тест і
      API-тест: поточні ціни, неактивний товар у `skipped`, замовлення не
      створюється, 404 для невідомого номера (КП15).
- [ ] `orders`: `EraseCustomerData` і
      `DELETE /api/v1/admin/customers/{id}/personal-data` (знеособлення
      замовлень і нотаток історії статусів, `customer_events.delete_by_phone`,
      `delete_customer`) + unit-тест порядку кроків та ідемпотентності,
      інтеграційний тест: немає імені, телефону, адреси; свята й картка
      видалені; `sales_overview` повертає ту саму виручку (КП16).
- [ ] Аналітика 011: сегменти списку клієнтів з `segments_by_phone`,
      значення `lost`, пропуск замовлень з порожнім телефоном; видалити
      `classify_customer_segment` з `orders/domain/analytics.py` +
      оновлені unit- та API-тести 011 (КП12, КП16).
- [ ] `scripts/rebuild_customer_orders.py` — ідемпотентне перебудування
      проєкції через фасади + інтеграційний тест: повторний запуск не
      змінює даних.
- [ ] `make openapi`; `EXPLAIN (ANALYZE, BUFFERS)` на 10 тис. клієнтів і
      30 тис. замовлень для списку з пошуком і фільтром сегмента, агрегату
      перерахунку і `customer-insights` — результат у PR (КП5, КП18).

## Фронтенд

- [ ] `shared/api/admin.ts` і `shared/api/storefront.ts`: типи й методи за
      `contracts/openapi.json` (`Customer*`, `CustomerInsights`,
      `RepeatDraft`, `listOrders({phone})`, `segment: … | "lost"`,
      `marketing_consent`); `npm run typecheck` зелений (КП18).
- [ ] `shared/lib/customers.ts` + `shared/lib/__tests__/customers.test.ts`:
      підписи сегментів і каналів, посилання `tel:`/Viber/Telegram,
      нормалізація телефону для пошуку, заготовка повтору → стан форми
      ручного замовлення зі списком пропущених назв (КП15).
- [ ] `features/admin/CustomersTab.tsx` і вкладка «Клієнти» в адмінці:
      пошук, чипи сегментів і тегів, перемикач згоди, сортування, «Показати
      ще»; без горизонтального скролу на 360 px (КП4, КП17).
- [ ] `features/admin/CustomerCard.tsx`: контакт, показники, історія з фото,
      уподобання, свята (019), нотатки, теги, згода, швидкі дії ≥ 40 px,
      редагування зі спінером/снекбаром, видалення з власним діалогом
      підтвердження; 360 px без горизонтального скролу (КП8, КП9, КП10,
      КП11, КП16, КП17).
- [ ] `OrdersSalonTab`: посилання на картку клієнта, кнопка «Повторити
      замовлення» з попередженням про пропущені товари, редагування телефону
      в замовленні (КП1, КП15).
- [ ] Чекбокс згоди в оформленні (`features/checkout`), не відмічений за
      замовчуванням, текст дослівно зі спеки з посиланням на політику +
      Vitest для збирання запиту з `marketing_consent` (КП13).
- [ ] Сторінка `app/(shop)/polityka-konfidentsiinosti/page.tsx` (Server
      Component, текст у `shared/config/privacy.ts`, `title`, canonical) і
      посилання в підвалі; `npm run build` містить сторінку (КП14).

## Завершення
- [ ] `make check` і `npm run typecheck && npm test && npm run build` зелені (КП18).
- [ ] Чек-лист `AGENTS.md` §7 пройдено; статус у `spec.md` → «реалізовано»;
      рядок у `specs/README.md` оновлено.
