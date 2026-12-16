import type { ReactNode } from "react";

import { CartProvider } from "@/features/cart/CartProvider";
import { UtmCapture } from "@/features/marketing/UtmCapture";
import { MOBILE_BAR_SPACE_CLASS } from "@/shared/lib/mobileBar";

import { MobileNav } from "./MobileNav";
import { SiteFooter } from "./SiteFooter";
import { SiteHeader } from "./SiteHeader";

/**
 * Storefront frame: cart state, header, footer, bottom navigation, ad-mark capture.
 * The bottom navigation replaces the old floating cart bar (specs/023-mobile-buy-bar):
 * one fixed bar at a time, with room reserved under the content so nothing is covered.
 */
export function ShopShell({ children }: { children: ReactNode }) {
  return (
    <CartProvider>
      <UtmCapture />
      <SiteHeader />
      <main className={`bg-white ${MOBILE_BAR_SPACE_CLASS}`}>{children}</main>
      <SiteFooter />
      <MobileNav />
    </CartProvider>
  );
}
