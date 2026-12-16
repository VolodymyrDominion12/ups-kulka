# 023 — Задачі

Порядок — за `frontend/AGENTS.md`: чиста логіка з тестом → компонент → сторінка.
Кожна задача — маленький крок, після якого `npm run typecheck && npm test` зелені.
Познач `[x]` у тому ж коміті, де задачу зроблено. У дужках — критерій приймання.

## Чиста логіка
- [ ] `shared/lib/mobileBar.ts`: `resolveMobileBar`, `activeNavTab` +
      `__tests__/mobileBar.test.ts` (КП: панелі не рендеряться одночасно;
      на кошику/оформленні/«Дякуємо» панелей немає; активний таб за шляхом).

## Компоненти
- [ ] `features/cart/ProductBuyBar.tsx`: ціна + `AddToCartButton`,
      `IntersectionObserver` на `[data-product-cta]`, `sm:hidden`,
      safe-area (КП: CTA в першому екрані на 360 px; ховається при видимій кнопці).
- [ ] `widgets/MobileNav.tsx`: 4 таби ≥ 44 px, лічильник кошика,
      `aria-current` (КП: таби ≥ 44 px; лічильник збігається з шапкою).
- [ ] `CatalogControls`: фокус поля за `?focus=search`, параметр прибирається
      через `router.replace` (КП: таб «Пошук» фокусує поле).
- [ ] `SiteHeader`: іконка дзвінка `sm:hidden` ≥ 44 px (КП: телефон у шапці).

## Інтеграція в сторінки
- [ ] `ShopShell`: монтує `MobileNav`, нижній відступ `main`,
      `MobileCartBar` не дублюється з навігацією (КП: контент не перекритий;
      одна панель за раз).
- [ ] `/tovar/[slug]`: `data-product-cta` на основній кнопці, монтування
      `ProductBuyBar`, нижній відступ (КП: CTA в першому екрані).

## Перевірка
- [ ] Ручна перевірка 360×640: CTA видно без прокрутки; панель ховається, коли
      основна кнопка у viewport; немає горизонтального скролу; футер і FAQ не
      перекриті; на 768 px панелей немає.
- [ ] `npm run typecheck && npm test && npm run build` зелені.
- [ ] Чек-лист `AGENTS.md` §7; статус у `spec.md` → «реалізовано»;
      рядок у `specs/README.md` оновлено.
