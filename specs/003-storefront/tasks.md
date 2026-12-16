# 003 — Задачі

- [x] Специфікація й план
- [x] `shared/lib`: гроші, телефон, UTM, кошик, тіло замовлення + тести Vitest
- [x] Клієнт API вітрини, конфіг магазину
- [x] Сутність товару: фото з `srcset`, картка, ціна
- [x] Кошик: провайдер, кнопки, нижня панель
- [x] Сторінки: головна, каталог, категорія, товар, кошик, оформлення, «Дякуємо»
- [x] `sitemap.xml`, `robots.txt`, schema.org Product, `noindex` для службових
- [x] Окремий layout і manifest для `/admin`
- [ ] `npm install && npm run typecheck && npm test && npm run build` на машині розробника
- [ ] Lighthouse mobile ≥ 90 на staging
- [x] Пошук і сортування (потрібні в API) → specs/014-search-sort

## Хвиля 1 конверсійного плану (2026-12-16, docs/design/conversion-plan.md)

- [x] Контраст WCAG AA: токени `--rose-ink`, `--badge`, `--line-strong`
      (`globals.css`, `tailwind.config.ts`), затемнені акценти слайдерів
      (`shared/lib/slides.ts`); чиста логіка `shared/lib/contrast.ts` +
      `contrast.test.ts` (КП: бейдж, чипи, межі, тони слайдерів).
- [x] Українська сторінка 404 `app/not-found.tsx` з каталогом і телефоном
      (КП: некоректний URL не втрачає покупця).
- [x] LCP: `priorityCount` у `ProductGrid` — на головній картки ліниві,
      `fetchpriority="high"` лише в hero (КП: один пріоритетний образ).
- [x] `shouldLoadSlidePhoto` + `sliderPhotos.test.ts`: у DOM фото активного
      слайдера й сусідів (5 → 3 фото, −108 КБ на першому екрані).
- [x] FAQ без застарілої обіцянки «онлайн-оплату підключаємо найближчим часом».
- [x] Шари: `ATTRIBUTION_STORAGE_KEY` → `shared/lib/utm.ts`, групування тегів →
      `shared/lib/tags.ts`; `shared` більше не імпортує `features`/`widgets`.
- [x] `docs/design/tokens.css`, `tailwind.theme.ts`, таблиця палітри в
      `docs/design/README.md` синхронізовані з кодом.
- [x] `npm run typecheck && npm test && npm run build` зелені (138 тестів).

## Хвиля 2, крок 1 (2026-12-16)

- [x] Стійкість сторінки товару: `shared/lib/optional.ts` + `optional.test.ts`;
      «Наші роботи» й «Схожі композиції» більше не валять сторінку при 500
      (КП: необов'язкові блоки не перетворюють товар на екран помилки).
- [x] Мобільна панель покупки й нижня навігація → спека
      [023-mobile-buy-bar](../023-mobile-buy-bar/spec.md) (КП: CTA в першому
      екрані на 360 px, одна панель за раз).
