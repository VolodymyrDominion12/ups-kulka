"use client";

import Link from "next/link";
import { useState } from "react";
import { ChevronLeft, ChevronRight, Images, X } from "lucide-react";

import type { WorkOut } from "@/shared/api/storefront";
import { responsiveImage } from "@/shared/lib/images";
import { formatUah } from "@/shared/lib/money";

interface WorkGallerySectionProps {
  works: WorkOut[];
  title?: string;
  subtitle?: string;
  showLinkedProducts?: boolean;
  ctaHref?: string;
  ctaLabel?: string;
}

export function WorkGallerySection({
  works,
  title,
  subtitle,
  showLinkedProducts = false,
  ctaHref,
  ctaLabel,
}: WorkGallerySectionProps) {
  const [selectedWork, setSelectedWork] = useState<WorkOut | null>(null);
  const [photoIndex, setPhotoIndex] = useState(0);

  if (works.length === 0) return null;

  const openWork = (work: WorkOut) => {
    setSelectedWork(work);
    setPhotoIndex(0);
  };

  const closeWork = () => {
    setSelectedWork(null);
    setPhotoIndex(0);
  };

  const activeImages = selectedWork?.images ?? [];
  const activeImage = activeImages[photoIndex] ?? activeImages[0] ?? null;
  const activeSrc = activeImage ? responsiveImage(activeImage, 1280) : null;

  return (
    <section className={title ? "mt-14" : ""}>
      {title && (
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <h2 className="font-display text-2xl font-bold tracking-tight text-ink">
              {title}
            </h2>
            {subtitle && <p className="mt-1 text-sm text-muted">{subtitle}</p>}
          </div>
          {ctaHref && ctaLabel && (
            <Link
              href={ctaHref}
              className="inline-flex min-h-[40px] items-center rounded-full border border-line bg-white px-4 text-sm font-semibold text-rose-deep hover:border-rose"
            >
              {ctaLabel}
            </Link>
          )}
        </div>
      )}

      <ul className="mt-6 grid grid-cols-2 gap-x-3 gap-y-6 sm:grid-cols-3 sm:gap-x-5 lg:grid-cols-4">
        {works.map((work) => {
          const cover = work.images[0] ? responsiveImage(work.images[0], 640) : null;
          return (
            <li
              key={work.id}
              id={work.slug}
              className="flex flex-col overflow-hidden rounded-3xl border border-line bg-white shadow-sm transition hover:shadow-card"
            >
              <button
                type="button"
                onClick={() => openWork(work)}
                className="group relative aspect-[4/5] w-full overflow-hidden bg-surface text-left"
              >
                {cover ? (
                  <img
                    src={cover.src}
                    srcSet={cover.srcSet}
                    sizes="(max-width: 640px) 46vw, (max-width: 1024px) 30vw, 23vw"
                    alt={work.title}
                    loading="lazy"
                    className="h-full w-full object-cover transition duration-300 group-hover:scale-[1.03]"
                    style={
                      work.images[0]?.blur_data_url
                        ? {
                            backgroundImage: `url(${work.images[0].blur_data_url})`,
                            backgroundSize: "cover",
                          }
                        : undefined
                    }
                  />
                ) : (
                  <div className="flex h-full items-center justify-center text-muted">
                    🎈
                  </div>
                )}
                {work.images.length > 1 && (
                  <span className="absolute right-2.5 top-2.5 inline-flex items-center gap-1 rounded-full bg-ink/75 px-2.5 py-1 text-[11px] font-bold text-white backdrop-blur">
                    <Images className="h-3 w-3" />
                    {work.images.length}
                  </span>
                )}
              </button>

              <div className="flex flex-1 flex-col gap-2 p-3 sm:p-4">
                <button
                  type="button"
                  onClick={() => openWork(work)}
                  className="text-left font-display text-sm font-bold leading-snug text-ink hover:text-rose-deep sm:text-base"
                >
                  {work.title}
                </button>
                {work.description && (
                  <p className="line-clamp-2 text-xs text-muted sm:text-sm">
                    {work.description}
                  </p>
                )}

                {showLinkedProducts && work.products.length > 0 && (
                  <div className="mt-auto flex flex-wrap gap-1.5 pt-2">
                    {work.products.slice(0, 3).map((prod) => (
                      <Link
                        key={prod.id}
                        href={`/tovar/${prod.slug}`}
                        className="inline-flex min-h-[32px] max-w-full items-center rounded-full bg-accent-soft px-2.5 py-1 text-[11px] font-semibold text-rose-deep hover:bg-rose-deep hover:text-white"
                      >
                        <span className="truncate">{prod.name}</span>
                      </Link>
                    ))}
                    {work.products.length > 3 && (
                      <button
                        type="button"
                        onClick={() => openWork(work)}
                        className="inline-flex min-h-[32px] items-center rounded-full border border-line px-2.5 py-1 text-[11px] font-semibold text-muted"
                      >
                        +{work.products.length - 3}
                      </button>
                    )}
                  </div>
                )}
              </div>
            </li>
          );
        })}
      </ul>

      {/* Lightbox Modal */}
      {selectedWork && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label={selectedWork.title}
          className="fixed inset-0 z-50 flex items-center justify-center bg-ink/80 p-3 backdrop-blur-sm sm:p-6"
          onClick={closeWork}
        >
          <div
            className="max-h-[92vh] w-full max-w-3xl overflow-y-auto rounded-3xl bg-white p-4 shadow-2xl sm:p-6"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-start justify-between gap-3">
              <div>
                <h3 className="font-display text-lg font-bold text-ink sm:text-xl">
                  {selectedWork.title}
                </h3>
                {activeImages.length > 1 && (
                  <p className="text-xs text-muted">
                    Фото {photoIndex + 1} з {activeImages.length}
                  </p>
                )}
              </div>
              <button
                type="button"
                onClick={closeWork}
                aria-label="Закрити"
                className="inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-full border border-line bg-surface text-ink hover:border-rose"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            {activeSrc && (
              <div className="relative mt-4 overflow-hidden rounded-2xl bg-surface">
                <img
                  src={activeSrc.src}
                  srcSet={activeSrc.srcSet}
                  sizes="(max-width: 768px) 92vw, 720px"
                  alt={selectedWork.title}
                  className="mx-auto max-h-[60vh] w-full object-contain"
                />
                {activeImages.length > 1 && (
                  <>
                    <button
                      type="button"
                      aria-label="Попереднє фото"
                      onClick={() =>
                        setPhotoIndex((i) => (i - 1 + activeImages.length) % activeImages.length)
                      }
                      className="absolute left-2 top-1/2 inline-flex h-10 w-10 -translate-y-1/2 items-center justify-center rounded-full bg-white/90 text-ink shadow"
                    >
                      <ChevronLeft className="h-5 w-5" />
                    </button>
                    <button
                      type="button"
                      aria-label="Наступне фото"
                      onClick={() => setPhotoIndex((i) => (i + 1) % activeImages.length)}
                      className="absolute right-2 top-1/2 inline-flex h-10 w-10 -translate-y-1/2 items-center justify-center rounded-full bg-white/90 text-ink shadow"
                    >
                      <ChevronRight className="h-5 w-5" />
                    </button>
                  </>
                )}
              </div>
            )}

            {activeImages.length > 1 && (
              <div className="mt-3 flex gap-2 overflow-x-auto pb-1">
                {activeImages.map((img, idx) => {
                  const thumb = responsiveImage(img, 320);
                  return (
                    <button
                      key={img.media_id}
                      type="button"
                      onClick={() => setPhotoIndex(idx)}
                      className={`h-16 w-14 shrink-0 overflow-hidden rounded-xl border-2 ${
                        idx === photoIndex ? "border-rose-deep" : "border-transparent opacity-70"
                      }`}
                    >
                      {thumb && (
                        <img
                          src={thumb.src}
                          alt=""
                          className="h-full w-full object-cover"
                        />
                      )}
                    </button>
                  );
                })}
              </div>
            )}

            {selectedWork.description && (
              <p className="mt-4 whitespace-pre-line text-sm text-ink/85">
                {selectedWork.description}
              </p>
            )}

            {selectedWork.products.length > 0 && (
              <div className="mt-5 border-t border-line pt-4">
                <h4 className="text-xs font-bold uppercase tracking-wider text-muted">
                  Товари з цієї роботи
                </h4>
                <ul className="mt-2.5 grid gap-2 sm:grid-cols-2">
                  {selectedWork.products.map((prod) => (
                    <li key={prod.id}>
                      <Link
                        href={`/tovar/${prod.slug}`}
                        onClick={closeWork}
                        className="flex min-h-[48px] items-center justify-between gap-3 rounded-2xl border border-line bg-surface px-3.5 py-2 hover:border-rose"
                      >
                        <span className="text-sm font-semibold text-ink">{prod.name}</span>
                        <span className="shrink-0 text-sm font-bold text-rose-deep">
                          {formatUah(prod.price_kopecks)}
                        </span>
                      </Link>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        </div>
      )}
    </section>
  );
}
