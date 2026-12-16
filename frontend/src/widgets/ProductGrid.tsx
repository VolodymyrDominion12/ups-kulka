import Link from "next/link";

import { ProductCard } from "@/entities/product/ProductCard";
import { toCartProduct } from "@/entities/product/toCartProduct";
import { AddToCartButton } from "@/features/cart/AddToCartButton";
import type { ProductPageOut } from "@/shared/api/storefront";
import { SHOP } from "@/shared/config/shop";
import { buildPageHref, hasActiveFilters, type CatalogFilters } from "@/shared/lib/paging";

interface Props {
  page: ProductPageOut;
  /** Base path for page links: "/kulky" or "/kulky/<tag>". */
  basePath: string;
  /** Active search/sort/sale: kept in pagination links and in the empty state. */
  filters?: CatalogFilters;
  /** First cards may load eagerly on a catalogue page (not on the home page). */
  priorityCount?: number;
}

const NO_FILTERS: CatalogFilters = { q: "", sort: "newest", onSale: false };

export function ProductGrid({ page, basePath, filters = NO_FILTERS, priorityCount = 0 }: Props) {
  if (page.items.length === 0) {
    // A narrowed search that found nothing is not an empty collection: offer a way out.
    if (hasActiveFilters(filters)) {
      return (
        <div className="rounded-panel bg-white px-6 py-14 text-center">
          <p className="font-display text-xl font-bold">Нічого не знайшли</p>
          <p className="mx-auto mt-2 max-w-[44ch] text-muted">
            {filters.q.trim()
              ? `За запитом «${filters.q.trim()}» немає композицій. Спробуйте інше слово або подивіться весь каталог.`
              : "З цими фільтрами немає композицій. Скиньте їх або подивіться весь каталог."}
          </p>
          <div className="mt-6 flex flex-wrap justify-center gap-3">
            <Link
              href={basePath}
              className="inline-flex h-12 items-center rounded-full bg-rose-deep px-6 font-bold text-white transition hover:bg-ink"
            >
              Показати все
            </Link>
            <a
              href={SHOP.instagramUrl}
              target="_blank"
              rel="noreferrer"
              className="inline-flex h-12 items-center rounded-full bg-accent-soft px-6 font-bold text-rose-ink"
            >
              Написати в Instagram
            </a>
          </div>
        </div>
      );
    }
    return (
      <div className="rounded-panel bg-white px-6 py-14 text-center">
        <p className="font-display text-xl font-bold">Тут скоро зʼявляться композиції</p>
        <p className="mx-auto mt-2 max-w-[44ch] text-muted">
          Напишіть нам в Instagram, і ми зберемо подарунок під ваш запит.
        </p>
        <a
          href={SHOP.instagramUrl}
          target="_blank"
          rel="noreferrer"
          className="mt-6 inline-flex h-12 items-center rounded-full bg-accent-soft px-6 font-bold text-rose-ink"
        >
          Написати в Instagram
        </a>
      </div>
    );
  }

  const current = Math.floor(page.offset / page.limit) + 1;
  const pages = Math.max(1, Math.ceil(page.total / page.limit));
  const href = (n: number) => buildPageHref(basePath, n, filters);

  return (
    <>
      <ul className="grid grid-cols-2 gap-x-3 gap-y-7 sm:grid-cols-3 sm:gap-x-5 lg:grid-cols-4">
        {page.items.map((product, i) => (
          <ProductCard
            key={product.id}
            product={product}
            priority={i < priorityCount}
            action={<AddToCartButton product={toCartProduct(product)} compact />}
          />
        ))}
      </ul>
      {pages > 1 && (
        <nav aria-label="Сторінки каталогу" className="mt-10 flex items-center justify-center gap-3">
          {current > 1 && (
            <Link
              href={href(current - 1)}
              rel="prev"
              className="inline-flex h-12 items-center rounded-full bg-accent-soft px-5 font-bold text-rose-ink"
            >
              Попередні
            </Link>
          )}
          <span className="tabular-nums text-muted">
            {current} з {pages}
          </span>
          {current < pages && (
            <Link
              href={href(current + 1)}
              rel="next"
              className="inline-flex h-12 items-center rounded-full bg-rose-deep px-5 font-bold text-white"
            >
              Наступні
            </Link>
          )}
        </nav>
      )}
    </>
  );
}
