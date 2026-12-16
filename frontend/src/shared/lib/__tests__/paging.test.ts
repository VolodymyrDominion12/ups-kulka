import { describe, expect, it } from "vitest";

import { buildPageHref, catalogQueryString, hasActiveFilters } from "../paging";

describe("catalogQueryString", () => {
  it("is empty for the default view (no params in the URL)", () => {
    expect(catalogQueryString({ page: 1, q: "", sort: "newest", onSale: false })).toBe("");
  });

  it("keeps search, sort and sale together", () => {
    expect(
      catalogQueryString({ page: 1, q: "серце", sort: "price_asc", onSale: true }),
    ).toBe("q=%D1%81%D0%B5%D1%80%D1%86%D0%B5&sort=price_asc&sale=1");
  });

  it("omits the default sort but keeps an explicit one", () => {
    expect(catalogQueryString({ page: 2, q: "", sort: "newest", onSale: false })).toBe("page=2");
    expect(catalogQueryString({ page: 1, q: "", sort: "price_desc", onSale: false })).toBe(
      "sort=price_desc",
    );
  });

  it("trims the query and drops a blank one", () => {
    expect(catalogQueryString({ page: 1, q: "  дракон  ", sort: "newest", onSale: false })).toBe(
      "q=%D0%B4%D1%80%D0%B0%D0%BA%D0%BE%D0%BD",
    );
    expect(catalogQueryString({ page: 1, q: "   ", sort: "newest", onSale: false })).toBe("");
  });
});

describe("buildPageHref", () => {
  const filters = { q: "серце", sort: "price_asc" as const, onSale: false };

  it("keeps the filters when moving to the next page (the pagination bug)", () => {
    // Before the fix this produced "/kulky?page=2" and lost q + sort,
    // so page 2 showed all 211 products instead of the 23 matches.
    expect(buildPageHref("/kulky", 2, filters)).toBe(
      "/kulky?q=%D1%81%D0%B5%D1%80%D1%86%D0%B5&sort=price_asc&page=2",
    );
  });

  it("keeps the sale filter on a collection page", () => {
    expect(buildPageHref("/kulky/den-narodzhennia", 3, { q: "", sort: "newest", onSale: true })).toBe(
      "/kulky/den-narodzhennia?sale=1&page=3",
    );
  });

  it("returns the clean base path for page 1 without filters", () => {
    expect(buildPageHref("/kulky", 1, { q: "", sort: "newest", onSale: false })).toBe("/kulky");
  });

  it("still carries filters on page 1 (canonical stays on the clean URL)", () => {
    expect(buildPageHref("/kulky", 1, filters)).toBe(
      "/kulky?q=%D1%81%D0%B5%D1%80%D1%86%D0%B5&sort=price_asc",
    );
  });

  it("never emits page=1", () => {
    expect(buildPageHref("/kulky", 1, { q: "", sort: "newest", onSale: true })).toBe("/kulky?sale=1");
    expect(buildPageHref("/kulky", 0, { q: "", sort: "newest", onSale: false })).toBe("/kulky");
  });
});

describe("hasActiveFilters", () => {
  it("is false for the default catalogue view", () => {
    expect(hasActiveFilters({ q: "", sort: "newest", onSale: false })).toBe(false);
    expect(hasActiveFilters({ q: "   ", sort: "newest", onSale: false })).toBe(false);
  });

  it("is true when any filter narrows the result", () => {
    expect(hasActiveFilters({ q: "дракон", sort: "newest", onSale: false })).toBe(true);
    expect(hasActiveFilters({ q: "", sort: "price_asc", onSale: false })).toBe(true);
    expect(hasActiveFilters({ q: "", sort: "newest", onSale: true })).toBe(true);
  });
});
