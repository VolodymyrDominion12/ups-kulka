import type { Metadata } from "next";
import Link from "next/link";

import { worksApi } from "@/shared/api/storefront";
import { SHOP } from "@/shared/config/shop";
import { WorkGallerySection } from "@/widgets/WorkGallerySection";

export const dynamic = "force-dynamic";

const PAGE_SIZE = 24;

export const metadata: Metadata = {
  title: `Наші роботи — живі фото композицій | ${SHOP.name}`,
  description:
    "Реальні фото виконаних замовлень і святкових оформлень повітряними кульками в Києві від УПС! Кулька.",
  alternates: { canonical: "/nashi-roboty" },
};

type SearchParams = Promise<{ page?: string }>;

export default async function OurWorksPage({ searchParams }: { searchParams: SearchParams }) {
  const sp = await searchParams;
  const parsedPage = Number(sp.page ?? "1");
  const currentPage = Number.isFinite(parsedPage) && parsedPage >= 1 ? Math.floor(parsedPage) : 1;
  const offset = (currentPage - 1) * PAGE_SIZE;

  const page = await worksApi.list({ limit: PAGE_SIZE, offset });
  const totalPages = Math.max(1, Math.ceil(page.total / PAGE_SIZE));

  return (
    <div className="mx-auto max-w-6xl px-4 pb-16 pt-6 sm:px-6">
      <nav aria-label="Навігація" className="mb-4 text-sm text-muted">
        <Link href="/" className="hover:text-ink">
          Головна
        </Link>
        <span aria-hidden="true"> / </span>
        <span className="text-ink">Наші роботи</span>
      </nav>

      <header className="max-w-2xl">
        <h1 className="font-display text-[clamp(28px,4vw,42px)] font-bold leading-tight tracking-tight text-ink">
          Наші роботи
        </h1>
        <p className="mt-2 text-base text-muted">
          Живі фото оформлень та композицій з повітряних кульок, які ми створили для свят у Києві.
          Натисніть на роботу, щоб переглянути фото й перейти до товарів із кадру.
        </p>
      </header>

      {page.items.length === 0 ? (
        <div className="mt-10 rounded-3xl border border-line bg-white p-8 text-center">
          <p className="font-display text-lg font-bold text-ink">
            Галерея наших робіт скоро поповниться 🎈
          </p>
          <p className="mt-2 text-sm text-muted">
            Тим часом перегляньте готові композиції у каталозі.
          </p>
          <Link
            href="/kulky"
            className="mt-5 inline-flex min-h-[46px] items-center rounded-full bg-ink px-6 text-sm font-bold text-white"
          >
            Перейти в каталог
          </Link>
        </div>
      ) : (
        <>
          <WorkGallerySection works={page.items} showLinkedProducts />

          {totalPages > 1 && (
            <nav
              aria-label="Сторінки галереї"
              className="mt-10 flex items-center justify-center gap-3"
            >
              {currentPage > 1 && (
                <Link
                  href={currentPage === 2 ? "/nashi-roboty" : `/nashi-roboty?page=${currentPage - 1}`}
                  className="inline-flex min-h-[44px] items-center rounded-full border border-line bg-white px-5 text-sm font-semibold text-ink hover:border-rose"
                >
                  ← Попередня
                </Link>
              )}
              <span className="text-sm font-semibold text-muted">
                Сторінка {currentPage} з {totalPages}
              </span>
              {currentPage < totalPages && (
                <Link
                  href={`/nashi-roboty?page=${currentPage + 1}`}
                  className="inline-flex min-h-[44px] items-center rounded-full border border-line bg-white px-5 text-sm font-semibold text-ink hover:border-rose"
                >
                  Наступна →
                </Link>
              )}
            </nav>
          )}
        </>
      )}
    </div>
  );
}
