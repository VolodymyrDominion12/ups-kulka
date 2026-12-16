"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { MessageCircle, Search, ShoppingBag, LayoutGrid } from "lucide-react";

import { useCart } from "@/features/cart/CartProvider";
import { SHOP } from "@/shared/config/shop";
import { activeNavTab, resolveMobileBar } from "@/shared/lib/mobileBar";

/**
 * Bottom navigation on phones (specs/023-mobile-buy-bar). Below 768 px the header
 * has no menu, so this is the way to reach the catalogue, search and the shop chat
 * from any page. Never shown together with the product buy bar.
 */
export function MobileNav() {
  const pathname = usePathname();
  const { count, ready } = useCart();
  if (resolveMobileBar(pathname) !== "nav") return null;

  const active = activeNavTab(pathname);
  const shown = ready ? count : 0;
  const base =
    "relative flex h-full min-w-0 flex-1 flex-col items-center justify-center gap-0.5 text-[11px] font-semibold transition";
  const on = "text-rose-deep";
  const off = "text-muted";

  return (
    <nav
      aria-label="Основні розділи"
      className="fixed inset-x-0 bottom-0 z-40 border-t border-line-strong bg-white/95 pb-[env(safe-area-inset-bottom)] shadow-[0_-8px_24px_-16px_rgba(163,86,107,0.45)] backdrop-blur sm:hidden"
    >
      <ul className="flex h-[60px] items-stretch">
        <li className="min-w-0 flex-1">
          <Link
            href="/kulky"
            aria-current={active === "catalog" ? "page" : undefined}
            className={`${base} ${active === "catalog" ? on : off}`}
          >
            <LayoutGrid size={21} aria-hidden="true" />
            Каталог
          </Link>
        </li>
        <li className="min-w-0 flex-1">
          <Link href="/kulky?focus=search" className={`${base} ${off}`}>
            <Search size={21} aria-hidden="true" />
            Пошук
          </Link>
        </li>
        <li className="min-w-0 flex-1">
          <Link
            href="/koshyk"
            aria-current={active === "cart" ? "page" : undefined}
            aria-label={`Кошик, товарів: ${shown}`}
            className={`${base} ${active === "cart" ? on : off}`}
          >
            <span className="relative">
              <ShoppingBag size={21} aria-hidden="true" />
              {shown > 0 && (
                <span className="absolute -right-2 -top-1.5 min-w-4 rounded-full bg-badge px-1 text-center text-[10px] font-bold leading-4 text-white">
                  {shown}
                </span>
              )}
            </span>
            Кошик
          </Link>
        </li>
        <li className="min-w-0 flex-1">
          <a
            href={SHOP.instagramUrl}
            target="_blank"
            rel="noreferrer"
            className={`${base} ${off}`}
          >
            <MessageCircle size={21} aria-hidden="true" />
            Написати
          </a>
        </li>
      </ul>
    </nav>
  );
}
