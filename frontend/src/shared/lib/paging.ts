/** `?page=N` from the URL: a positive integer, anything else is page 1. */
export function parsePage(value: string | string[] | undefined): number {
  const raw = Array.isArray(value) ? value[0] : value;
  const page = Number(raw);
  return Number.isInteger(page) && page >= 1 && page <= 1000 ? page : 1;
}

/** `?order=N` on the thank-you page: a positive order number or null. */
export function parseOrderNumber(value: string | string[] | undefined): number | null {
  const raw = Array.isArray(value) ? value[0] : value;
  if (!raw || !/^\d{1,9}$/.test(raw)) return null;
  const number = Number(raw);
  return number >= 1 ? number : null;
}

export type ProductSort = "newest" | "price_asc" | "price_desc";

/** `?sort=` from the URL: one of the supported values, otherwise "newest". */
export function parseSort(value: string | string[] | undefined): ProductSort {
  const raw = Array.isArray(value) ? value[0] : value;
  return raw === "price_asc" || raw === "price_desc" ? raw : "newest";
}

/** `?sale=1` / `?sale=true`: whether the "on sale" filter is active. */
export function parseOnSale(value: string | string[] | undefined): boolean {
  const raw = Array.isArray(value) ? value[0] : value;
  return raw === "true" || raw === "1";
}

/** `?q=` search query, capped at 120 chars (matches the API limit). */
export function parseQuery(value: string | string[] | undefined): string {
  const raw = Array.isArray(value) ? value[0] : value;
  return (raw ?? "").slice(0, 120);
}

/** The catalogue filters that live in the URL and must survive pagination. */
export interface CatalogFilters {
  q: string;
  sort: ProductSort;
  onSale: boolean;
}

/** True when the customer narrowed the catalogue (search, sort or sale). */
export function hasActiveFilters(filters: CatalogFilters): boolean {
  return Boolean(filters.q.trim()) || filters.sort !== "newest" || filters.onSale;
}

/**
 * Query string for a catalogue view. Defaults are omitted so the clean URL stays
 * canonical: `newest` and page 1 never appear as parameters.
 */
export function catalogQueryString(filters: CatalogFilters & { page: number }): string {
  const params = new URLSearchParams();
  const q = filters.q.trim();
  if (q) params.set("q", q);
  if (filters.sort !== "newest") params.set("sort", filters.sort);
  if (filters.onSale) params.set("sale", "1");
  if (filters.page > 1) params.set("page", String(filters.page));
  return params.toString();
}

/**
 * Link to a catalogue page that keeps the active filters. Dropping them used to
 * send the customer from a narrowed search back to the whole catalogue.
 */
export function buildPageHref(basePath: string, page: number, filters: CatalogFilters): string {
  const qs = catalogQueryString({ ...filters, page });
  return qs ? `${basePath}?${qs}` : basePath;
}
