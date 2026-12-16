/**
 * Which fixed bottom bar a storefront page shows on phones (specs/023-mobile-buy-bar).
 * Exactly one bar at a time: the product buy bar wins on a product page, the shop
 * navigation covers the rest, and checkout flows show none.
 */

export type MobileBar = "buy" | "nav" | "none";

export type NavTab = "catalog" | "search" | "cart" | "contact";

/** Pages where a bottom bar would cover the form or the confirmation. */
const NO_BAR_PREFIXES = ["/koshyk", "/oformlennia", "/diakuiemo", "/admin"];

export function resolveMobileBar(pathname: string): MobileBar {
  if (NO_BAR_PREFIXES.some((p) => pathname === p || pathname.startsWith(`${p}/`))) return "none";
  if (pathname.startsWith("/tovar/")) return "buy";
  return "nav";
}

/**
 * Highlighted tab for the current path. "search" is an action (it jumps to the
 * catalogue and focuses the field), so it is never the active tab.
 */
export function activeNavTab(pathname: string): Exclude<NavTab, "search"> | null {
  if (pathname === "/kulky" || pathname.startsWith("/kulky/")) return "catalog";
  if (pathname === "/koshyk") return "cart";
  if (pathname === "/kontakty") return "contact";
  return null;
}

/** Height reserved under the page content so a bar never covers the last element. */
export const MOBILE_BAR_SPACE_CLASS = "pb-[76px] sm:pb-0";
