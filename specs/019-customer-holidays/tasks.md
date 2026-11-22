# 019 — Задачі

Порядок — за `backend/AGENTS.md` («Додавання нової функції»). Кожна задача —
маленький крок, після якого `make check` зелений. Познач `[x]` у тому ж коміті,
де задачу зроблено. У дужках — критерій приймання зі `spec.md`, який закриває
задача.

## Бекенд

- [ ] Винести `PhoneNumber` та `InvalidPhone` у
      `shared/domain/phone.py`; `orders.domain.errors` реекспортує
      `InvalidPhone`, наявні тести зелені (передумова для 019).
- [ ] Домен `CustomerEvent`, `EventType`, `EventAction`, `next_occurrence`,
      `is_due`, `occurrence_status` + unit-тести: звичайна дата, 29 лютого,
      сьогодні, кінець року, одноразова минула подія (КП: 4, 5, 6, 7).
- [ ] Порти `CustomerEventRepository`, `CustomerEventsUnitOfWorkFactory`,
      `CustomerEventsAdminGuard`; use cases `CreateCustomerEvent`,
      `UpdateCustomerEvent`, `DeleteCustomerEvent`, `ListCustomerEvents`,
      `ListUpcomingCustomerEvents`, `RecordCustomerEventAction` + unit-тести з
      фейками: 401, 404, consent, валідація, дія для поточного наступу
      (КП: 1, 2, 4, 5, 7).
- [ ] ORM-таблиця `customer_events`, міграція `0010_customer_events`,
      індекси з `plan.md`, оборотний `downgrade` (КП: 4, 7).
- [ ] SQLAlchemy-репозиторій + UoW + інтеграційні тести: create/list/upcoming/
      action, `assert_max_queries(2)` на 1 і 10+ подіях (КП: 4, 7).
- [ ] Pydantic-схеми, тонкий роутер, DI-контейнер модуля й реєстрація в
      `container.py`, API-тести: 401, CRUD, 422 `invalid_phone`,
      `consent_required`, `invalid_customer_event`, `invalid_event_action`,
      сортування `upcoming` (КП: 2, 3, 4, 5, 7).
- [ ] `make openapi`; `contracts/openapi.json` містить нові ендпоінти й схеми.

## Фронтенд

- [ ] `shared/api/admin.ts`: типи й методи `listCustomerEvents`,
      `listUpcomingCustomerEvents`, `createCustomerEvent`,
      `updateCustomerEvent`, `deleteCustomerEvent`,
      `recordCustomerEventAction` (КП: 1–7).
- [ ] `CustomerEventModal`: створення з замовлення (контакт і дата підставлені),
      створення з підказки, редагування, чекбокс згоди для `birthday_child`,
      нагадування 3/7/14/30, збереження через `run` (КП: 1, 2, 8).
- [ ] Кнопка «🎂 Свято» на картці замовлення в `OrdersSalonTab`; після
      збереження — снекбар і оновлення списку/лічильника (КП: 1, 8).
- [ ] `CustomerEventsPanel`: найближчі 30 днів, групи `0–7/8–14/15–30`,
      підсвітка «Час писати», картка з контактом, джерелом замовлення й діями
      Viber/Telegram (КП: 3, 8).
- [ ] Дії «Звʼязалися / Замовили / Пропустити / Нове»; після дії стан
      оновлюється без перезавантаження; наступного року — знову «Нове»
      (КП: 4, 5).
- [ ] Блок «Підказки з минулих замовлень» із `getAnniversaries(30)`;
      фільтрація за телефоном + місяцем/днем проти `upcoming`; кнопка
      «Додати в календар» відкриває форму з підставленими даними (КП: 6).
- [ ] Фільтри за типом, місяцем, пошук; редагування й видалення з
      підтвердженням (КП: 7, 8).
- [ ] Замінити старий inline-радар у `AnalyticsMarketingTab` на
      `CustomerEventsPanel`, підпис «🎂 Свята» (КП: 3, 6).
- [ ] `shared/lib/customerEvents.ts` + Vitest: групування, `formatDaysUntil`,
      `buildGreetingText`, `eventTypeLabel`; `npm run typecheck && npm test &&
      npm run build` (КП: 8).

## Завершення

- [ ] `make check` зелений; міграція `upgrade → downgrade → upgrade`;
      `python3 scripts/check_specs.py` зелений.
- [ ] Чек-лист `AGENTS.md` §7 пройдено; статус у `spec.md` → «реалізовано»;
      рядок у `specs/README.md` оновлено; `tasks.md` — усі `[x]`.
