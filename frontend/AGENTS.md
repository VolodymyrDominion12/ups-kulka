# frontend/AGENTS.md — правила фронтенду

Спочатку прочитай кореневий [`AGENTS.md`](../AGENTS.md) і
[`specs/README.md`](../specs/README.md). Тут — правила для `frontend/src/`.
Next.js (App Router), TypeScript, Tailwind, Vitest. Node.js 22.

## Шари (Feature-Sliced, спрощено)

```text
src/
  app/        маршрути Next.js: (shop)/ — вітрина, admin/ — адмінка; лише збирає сторінку
  widgets/    великі блоки сторінки (шапка, сітка товарів, hero)
  features/   дії користувача (кошик, оформлення, адмін-вкладки, маркетинг)
  entities/   сутності предметної області (product)
  shared/     api/ (клієнт API), lib/ (чиста логіка), ui/, config/
```

- Імпорт — лише **вниз**: `app → widgets → features → entities → shared`.
  `shared` не імпортує нічого з верхніх шарів.
  Відомі порушення, які треба прибрати (не додавай нових):
  `shared/lib/banner.ts → features/marketing`, тест `helpers.test.ts → widgets`.
- Імпорти через аліас `@/`.

## Дані й API

- Типи й виклики API — лише в `shared/api/` (`storefront.ts`, `admin.ts`).
  Компоненти не викликають `fetch` напряму.
- Типи відповідають `contracts/openapi.json`. Змінився контракт → оновлюєш
  типи в тому ж PR.
- Гроші приходять у копійках (`int`); форматування — лише через
  `shared/lib/money.ts`. Жодних `float`-обчислень цін.

## Рендеринг і швидкість (конституція I, II)

- Публічні сторінки — Server Components; `"use client"` лише там, де потрібна
  взаємодія (кошик, слайдер, форми, адмінка).
- Спершу верстаємо під 360–430 px.
- Зображення — через `next/image` / `<picture>`; LCP-зображення
  `fetchpriority="high"`, решта — lazy.
- Сторінки з фільтрами або пошуком у query — `noindex, follow` і canonical на
  чистий URL.

## Тексти

Усе, що бачить покупець або адмін, — українською. URL — латиницею
(офіційна транслітерація): `/kulky`, `/tovar/[slug]`, `/dostavka`.

## Тести

- Чиста логіка (ціни, кошик, телефон, парсери, перестановки) живе в
  `shared/lib/` і має Vitest-тест у `shared/lib/__tests__/` (`*.test.ts`).
- Логіку не тримаємо в компонентах: якщо в компоненті з'являється `if` по
  бізнес-правилу — винеси в `shared/lib` і покрий тестом.

## Перед завершенням

```bash
npm run typecheck && npm test && npm run build
```
