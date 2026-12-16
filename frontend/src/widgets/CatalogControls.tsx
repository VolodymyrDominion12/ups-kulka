"use client";

import { useEffect, useRef, useState } from "react";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { Search, X } from "lucide-react";

import { catalogQueryString, hasActiveFilters, type ProductSort } from "@/shared/lib/paging";

interface Props {
  q: string;
  sort: ProductSort;
  onSale: boolean;
}

/** Search + sort + sale filter. Updates the URL so results stay shareable and server-rendered. */
export function CatalogControls({ q, sort, onSale }: Props) {
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [value, setValue] = useState(q);

  useEffect(() => {
    setValue(q);
  }, [q]);

  // The bottom navigation's «Пошук» tab lands here with ?focus=search (spec 023).
  // Focus once, then drop the marker so the URL stays canonical and shareable.
  useEffect(() => {
    if (searchParams.get("focus") !== "search") return;
    inputRef.current?.focus();
    const params = new URLSearchParams(searchParams.toString());
    params.delete("focus");
    const qs = params.toString();
    router.replace(qs ? `${pathname}?${qs}` : pathname, { scroll: false });
  }, [searchParams, pathname, router]);

  function navigate(next: { q?: string; sort?: ProductSort; onSale?: boolean }) {
    // Changing a filter always returns to page 1: page 3 of the old result may not exist.
    const qs = catalogQueryString({
      page: 1,
      q: next.q ?? q,
      sort: next.sort ?? sort,
      onSale: next.onSale ?? onSale,
    });
    router.push(qs ? `${pathname}?${qs}` : pathname);
  }

  function submit(event: React.FormEvent) {
    event.preventDefault();
    navigate({ q: value.trim() });
  }

  const filtered = hasActiveFilters({ q, sort, onSale });

  return (
    <div className="mb-3 grid gap-3 sm:grid-cols-[1fr_auto_auto_auto]">
      <form onSubmit={submit} className="relative">
        <Search className="pointer-events-none absolute left-3.5 top-3 h-4 w-4 text-muted" />
        <input
          ref={inputRef}
          type="search"
          value={value}
          onChange={(event) => setValue(event.target.value)}
          placeholder="Пошук: дракон, серце, LOL…"
          aria-label="Пошук по каталогу"
          className="min-h-[44px] w-full rounded-full border border-line-strong bg-white pl-10 pr-4 text-sm text-ink focus:border-rose focus:outline-none"
        />
      </form>

      <select
        value={sort}
        onChange={(event) => navigate({ sort: event.target.value as ProductSort })}
        aria-label="Сортування"
        className="min-h-[44px] rounded-full border border-line-strong bg-white px-4 text-sm font-semibold text-ink focus:border-rose focus:outline-none"
      >
        <option value="newest">Новіші</option>
        <option value="price_asc">Ціна ↑</option>
        <option value="price_desc">Ціна ↓</option>
      </select>

      <button
        type="button"
        onClick={() => navigate({ onSale: !onSale })}
        aria-pressed={onSale}
        className={`min-h-[44px] rounded-full border px-4 text-sm font-semibold transition ${
          onSale
            ? "border-rose-deep bg-rose-deep text-white"
            : "border-line-strong bg-white text-ink hover:border-accent-dark"
        }`}
      >
        Акції
      </button>

      {filtered && (
        <button
          type="button"
          onClick={() => {
            setValue("");
            router.push(pathname);
          }}
          className="inline-flex min-h-[44px] items-center justify-center gap-1.5 rounded-full border border-line-strong bg-white px-4 text-sm font-semibold text-rose-deep transition hover:border-rose"
        >
          <X aria-hidden="true" className="h-4 w-4" />
          Скинути
        </button>
      )}
    </div>
  );
}
