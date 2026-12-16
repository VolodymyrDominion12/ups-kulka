"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import type { CartProduct } from "@/shared/lib/cart";
import { formatUah } from "@/shared/lib/money";

import { useCart } from "./CartProvider";

/** Selector of the in-page button this bar mirrors (set by the product page). */
export const PRODUCT_CTA_SELECTOR = "[data-product-cta]";

interface Props {
  product: CartProduct;
  oldPriceKopecks?: number | null;
}

/**
 * Fixed bottom buy bar on phones (specs/023-mobile-buy-bar). The product page is
 * taller than one screen, so the price and «Додати в кошик» stay reachable without
 * scrolling. Hides while the in-page button is visible to avoid two identical actions.
 */
export function ProductBuyBar({ product, oldPriceKopecks }: Props) {
  const { quantityOf, add, ready } = useCart();
  const [ctaVisible, setCtaVisible] = useState(false);
  const quantity = ready ? quantityOf(product.id) : 0;

  useEffect(() => {
    const target = document.querySelector(PRODUCT_CTA_SELECTOR);
    // No observer support: keep the bar visible so the CTA is always reachable.
    if (!target || typeof IntersectionObserver === "undefined") return;
    const observer = new IntersectionObserver(
      ([entry]) => setCtaVisible(entry.isIntersecting),
      { threshold: 0.5 },
    );
    observer.observe(target);
    return () => observer.disconnect();
  }, []);

  if (ctaVisible) return null;

  const oldPrice =
    oldPriceKopecks && oldPriceKopecks > product.priceKopecks ? oldPriceKopecks : null;

  return (
    <div className="fixed inset-x-0 bottom-0 z-40 border-t border-line-strong bg-white/95 px-3 pb-[max(8px,env(safe-area-inset-bottom))] pt-2 shadow-[0_-8px_24px_-16px_rgba(163,86,107,0.45)] backdrop-blur sm:hidden">
      <div className="flex items-center gap-3">
        <p className="min-w-0 shrink-0 font-extrabold tabular-nums text-rose-deep">
          <span className="block text-[17px] leading-tight">{formatUah(product.priceKopecks)}</span>
          {oldPrice !== null && (
            <s className="block text-[12px] font-medium leading-tight text-muted">
              <span className="sr-only">Стара ціна </span>
              {formatUah(oldPrice)}
            </s>
          )}
        </p>
        {quantity > 0 ? (
          <div className="flex min-w-0 flex-1 items-center gap-2">
            <span className="shrink-0 rounded-full bg-accent-soft px-3 py-2 text-sm font-bold text-rose-ink">
              У кошику: {quantity}
            </span>
            <Link
              href="/koshyk"
              className="inline-flex h-12 min-w-0 flex-1 items-center justify-center rounded-full bg-rose-deep px-4 font-bold text-white transition hover:bg-ink"
            >
              Оформити
            </Link>
          </div>
        ) : (
          <button
            type="button"
            onClick={() => add(product)}
            className="inline-flex h-12 min-w-0 flex-1 items-center justify-center rounded-full bg-rose-deep px-4 font-bold text-white transition hover:bg-ink active:scale-[0.98]"
          >
            Додати в кошик
          </button>
        )}
      </div>
    </div>
  );
}
