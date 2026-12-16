"use client";

import type { CSSProperties, KeyboardEvent, PointerEvent } from "react";
import { useCallback, useEffect, useRef, useState } from "react";
import { ArrowRight, ChevronLeft, ChevronRight, Heart } from "lucide-react";

import type { BannerImageOut } from "@/shared/api/storefront";
import { responsiveImage } from "@/shared/lib/images";
import {
  parseAccent,
  SLIDE_INTERVAL_MS,
  shouldLoadSlidePhoto,
  slideTabLabel,
  toneStyle,
  type SlideView,
} from "@/shared/lib/slides";

import { HeroButton } from "./HeroButton";

const SWIPE_PX = 48;

function Headline({ text, first }: { text: string; first: boolean }) {
  const Tag = first ? "h1" : "h2";
  return (
    <Tag className="slide-rise font-display text-[clamp(34px,5.2vw,64px)] font-bold leading-[1.04] tracking-[-0.03em] text-[color:var(--ink)]">
      {parseAccent(text).map((part, i) =>
        part.accent ? (
          <em
            key={i}
            className="font-accent text-[1.12em] font-semibold italic tracking-[-0.01em] text-[color:var(--accent)]"
          >
            {part.text}
          </em>
        ) : (
          <span key={i}>{part.text}</span>
        ),
      )}
    </Tag>
  );
}

/** A small CSS balloon on a string; purely decorative. */
function Balloon({ color, className, delay }: { color: string; className: string; delay: string }) {
  return (
    <span
      aria-hidden="true"
      className={`slide-balloon ${className}`}
      style={{ "--c": color, animationDelay: delay } as CSSProperties}
    />
  );
}

function ArchPhoto({
  image,
  mobile,
  alt,
  eager,
  load,
}: {
  image: BannerImageOut | null;
  mobile: BannerImageOut | null;
  alt: string;
  eager: boolean;
  /** False for far-away slides: keep the frame, skip the network request. */
  load: boolean;
}) {
  const desktop = image ? responsiveImage(image, 640) : null;
  const small = mobile ? responsiveImage(mobile, 640) : null;
  return (
    <div className="slide-arch relative aspect-[4/5] w-full overflow-hidden rounded-b-[36px] rounded-t-[999px] border-[6px] border-white/90 bg-white/50 shadow-[0_30px_60px_-30px_rgba(90,40,60,0.45)]">
      {load && desktop && image ? (
        <picture>
          {small && (
            <source media="(max-width: 767px)" srcSet={small.srcSet || small.src} sizes="70vw" />
          )}
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={desktop.src}
            srcSet={desktop.srcSet || undefined}
            sizes="(min-width: 768px) 420px, 70vw"
            alt={alt}
            width={image.width}
            height={image.height}
            loading={eager ? "eager" : "lazy"}
            fetchPriority={eager ? "high" : "auto"}
            decoding="async"
            style={{ backgroundImage: `url(${image.blur_data_url})`, backgroundSize: "cover" }}
            className="slide-photo h-full w-full object-cover"
          />
        </picture>
      ) : (
        <div
          className="balloon-placeholder h-full w-full"
          aria-hidden="true"
          style={
            image?.blur_data_url
              ? { backgroundImage: `url(${image.blur_data_url})`, backgroundSize: "cover" }
              : undefined
          }
        />
      )}
    </div>
  );
}

function Slide({
  slide,
  index,
  total,
  active,
  loadPhoto,
}: {
  slide: SlideView;
  index: number;
  total: number;
  active: boolean;
  loadPhoto: boolean;
}) {
  const tone = toneStyle(slide.tone);
  const vars = { "--ink": tone.ink, "--accent": tone.accent, background: tone.background };
  const [b1, b2, b3] = tone.balloons;

  return (
    <div
      role="group"
      aria-roledescription="слайд"
      aria-label={`${index + 1} з ${total}`}
      aria-hidden={!active}
      inert={!active}
      data-active={active}
      className="hero-slide relative isolate overflow-hidden [grid-area:stack]"
      style={vars as CSSProperties}
    >
      {/* soft light spots */}
      <span aria-hidden="true" className="pointer-events-none absolute -left-24 -top-24 -z-10 h-80 w-80 rounded-full bg-white/60 blur-3xl" />
      <span aria-hidden="true" className="pointer-events-none absolute -bottom-32 right-[18%] -z-10 h-96 w-96 rounded-full bg-white/40 blur-3xl" />

      <div className="grid items-center gap-5 px-6 pb-8 pt-7 sm:px-10 md:min-h-[540px] md:grid-cols-[1.08fr_0.92fr] md:gap-10 md:px-14 md:py-14">
        <div className="order-2 md:order-1">
          {slide.eyebrow && (
            <p className="slide-rise mb-4 inline-flex items-center gap-2 rounded-full bg-white/75 px-4 py-1.5 text-sm font-bold text-[color:var(--accent)] shadow-sm backdrop-blur">
              <Heart className="h-3.5 w-3.5 fill-current" aria-hidden="true" />
              {slide.eyebrow}
            </p>
          )}
          <Headline text={slide.headline} first={index === 0} />
          {slide.subtitle && (
            <p
              className={`slide-rise mt-4 max-w-[44ch] text-[15px] leading-relaxed md:mt-5 md:text-[17px] ${tone.dark ? "text-white/85" : "text-[color:color-mix(in_srgb,var(--ink)_80%,transparent)]"}`}
            >
              {slide.subtitle}
            </p>
          )}
          {(slide.ctaLabel || slide.cta2Label) && (
            <div className="slide-rise mt-7 flex flex-wrap items-center gap-3">
              {slide.ctaLabel && (
                <HeroButton
                  href={slide.ctaUrl}
                  campaignId={slide.campaignId}
                  layout={slide.layout}
                  className={`group gap-2 shadow-[0_12px_28px_-14px_rgba(80,30,50,0.7)] ${tone.dark ? "bg-white text-[#2a2236] hover:bg-[color:var(--accent)]" : "bg-[color:var(--ink)] text-white hover:bg-[color:var(--accent)]"}`}
                >
                  {slide.ctaLabel}
                  <ArrowRight className="h-4 w-4 transition group-hover:translate-x-0.5" aria-hidden="true" />
                </HeroButton>
              )}
              {slide.cta2Label && (
                <HeroButton
                  href={slide.cta2Url}
                  campaignId={slide.campaignId}
                  layout={slide.layout}
                  className={tone.dark ? "bg-white/15 text-white hover:bg-white/25" : "bg-white/70 text-[color:var(--ink)] hover:bg-white"}
                >
                  {slide.cta2Label}
                </HeroButton>
              )}
            </div>
          )}
        </div>

        <div className="relative order-1 mx-auto w-[54%] max-w-[260px] md:order-2 md:w-[82%] md:max-w-[400px]">
          {/* outline arch, offset behind the photo */}
          <span
            aria-hidden="true"
            className="absolute inset-0 translate-x-4 translate-y-4 rounded-b-[36px] rounded-t-[999px] border-2 border-[color:color-mix(in_srgb,var(--accent)_35%,transparent)]"
          />
          <ArchPhoto
            image={slide.image}
            mobile={slide.imageMobile}
            alt={slide.imageAlt}
            eager={index === 0}
            load={loadPhoto}
          />
          <Balloon color={b1} className="-left-10 top-[14%] h-16 w-14 md:-left-14 md:h-20 md:w-[68px]" delay="0s" />
          <Balloon color={b2} className="-right-6 top-[4%] h-12 w-10 md:-right-10 md:h-14 md:w-12" delay=".6s" />
          <Balloon color={b3} className="-left-4 bottom-[18%] hidden h-10 w-9 md:block" delay="1.2s" />
          <span aria-hidden="true" className="slide-sparkle left-[6%] top-[-4%]" />
          <span aria-hidden="true" className="slide-sparkle right-[-6%] top-[46%] [animation-delay:1.4s]" />
          <p className="absolute -bottom-3 left-1/2 hidden -translate-x-1/2 whitespace-nowrap rounded-full bg-white px-4 py-2 text-xs font-bold text-[color:var(--ink)] shadow-[0_10px_24px_-12px_rgba(80,30,50,0.5)] md:block">
            Київ · самовивіз або доставка таксі
          </p>
        </div>
      </div>
    </div>
  );
}

/**
 * Home slider (specs/018-home-slider). Slides share one grid cell, so the panel takes the
 * height of the tallest slide and never jumps. Autoplay pauses on hover, focus and a hidden
 * browser tab, resumes where it stopped, and is off under prefers-reduced-motion.
 */
export function HeroSlider({ slides }: { slides: SlideView[] }) {
  const [current, setCurrent] = useState(0);
  const [hovered, setHovered] = useState(false);
  const [focused, setFocused] = useState(false);
  const [tabHidden, setTabHidden] = useState(false);
  const [autoplay, setAutoplay] = useState(false);
  const pointerStart = useRef<number | null>(null);
  const remaining = useRef(SLIDE_INTERVAL_MS);
  const shownIndex = useRef(0);
  const total = slides.length;
  const paused = hovered || focused || tabHidden;

  const go = useCallback(
    (index: number) => setCurrent(((index % total) + total) % total),
    [total],
  );
  const next = useCallback(() => go(current + 1), [current, go]);
  const prev = useCallback(() => go(current - 1), [current, go]);

  // Autoplay starts after hydration (so the progress bar and the clock start together).
  useEffect(() => {
    const motion = window.matchMedia("(prefers-reduced-motion: reduce)");
    const update = () => setAutoplay(!motion.matches);
    const onVisibility = () => setTabHidden(document.visibilityState === "hidden");
    update();
    motion.addEventListener("change", update);
    document.addEventListener("visibilitychange", onVisibility);
    return () => {
      motion.removeEventListener("change", update);
      document.removeEventListener("visibilitychange", onVisibility);
    };
  }, []);

  useEffect(() => {
    if (shownIndex.current !== current) {
      shownIndex.current = current;
      remaining.current = SLIDE_INTERVAL_MS;
    }
    if (!autoplay || paused || total < 2) return;
    const startedAt = performance.now();
    const timer = window.setTimeout(next, remaining.current);
    return () => {
      window.clearTimeout(timer);
      remaining.current = Math.max(0, remaining.current - (performance.now() - startedAt));
    };
  }, [autoplay, current, next, paused, total]);

  if (total === 0) return null;

  const onKeyDown = (e: KeyboardEvent<HTMLElement>) => {
    if (e.key === "ArrowRight") next();
    if (e.key === "ArrowLeft") prev();
  };
  const onPointerDown = (e: PointerEvent<HTMLElement>) => {
    if (e.pointerType !== "mouse") pointerStart.current = e.clientX;
  };
  const onPointerUp = (e: PointerEvent<HTMLElement>) => {
    const start = pointerStart.current;
    pointerStart.current = null;
    if (start === null) return;
    const dx = e.clientX - start;
    if (dx <= -SWIPE_PX) next();
    if (dx >= SWIPE_PX) prev();
  };

  const progressStyle = {
    animationDuration: `${SLIDE_INTERVAL_MS}ms`,
    animationPlayState: paused ? "paused" : "running",
  } as CSSProperties;
  const accent = toneStyle(slides[current].tone).accent;

  return (
    <section
      aria-roledescription="карусель"
      aria-label="Головні пропозиції"
      className="mx-auto max-w-6xl px-3 pt-4 sm:px-6 md:pt-6"
      onKeyDown={onKeyDown}
      onPointerEnter={(e) => e.pointerType === "mouse" && setHovered(true)}
      onPointerLeave={(e) => e.pointerType === "mouse" && setHovered(false)}
      onFocus={() => setFocused(true)}
      onBlur={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget as Node | null)) setFocused(false);
      }}
    >
      <div
        className="grid touch-pan-y overflow-hidden rounded-[28px] [grid-template-areas:'stack'] md:rounded-[40px]"
        aria-live={paused ? "polite" : "off"}
        onPointerDown={onPointerDown}
        onPointerUp={onPointerUp}
        onPointerCancel={() => (pointerStart.current = null)}
      >
        {slides.map((slide, i) => (
          <Slide
            key={slide.key}
            slide={slide}
            index={i}
            total={total}
            active={i === current}
            loadPhoto={shouldLoadSlidePhoto(i, current, total)}
          />
        ))}
      </div>

      {total > 1 && (
        <div className="relative mt-4 flex items-center gap-3" style={{ "--accent": accent } as CSSProperties}>
          {/* Desktop: named tabs with a progress line. */}
          <div className="hidden min-w-0 flex-1 gap-2 md:flex" role="tablist" aria-label="Оберіть слайд">
            {slides.map((slide, i) => (
              <button
                key={slide.key}
                type="button"
                role="tab"
                aria-selected={i === current}
                onClick={() => go(i)}
                className={`group relative min-w-0 flex-1 overflow-hidden rounded-full px-4 py-2.5 text-left text-sm font-bold transition ${
                  i === current ? "bg-white text-ink shadow-sm" : "text-muted hover:bg-white/70 hover:text-ink"
                }`}
              >
                <span className="block truncate">{slideTabLabel(slide)}</span>
                <span aria-hidden="true" className="absolute inset-x-4 bottom-1 h-[3px] overflow-hidden rounded-full bg-line/70">
                  {autoplay && i === current && (
                    <span key={`bar-${current}`} className="slide-progress block h-full rounded-full" style={progressStyle} />
                  )}
                </span>
              </button>
            ))}
          </div>

          {/* Mobile: dots. */}
          <div className="flex flex-1 items-center gap-1.5 md:hidden">
            {slides.map((slide, i) => (
              <button
                key={slide.key}
                type="button"
                aria-label={`Слайд ${i + 1}: ${slideTabLabel(slide)}`}
                aria-current={i === current}
                onClick={() => go(i)}
                className="grid h-8 min-w-6 place-items-center"
              >
                <span
                  className={`block h-2 rounded-full transition-all ${i === current ? "w-6 bg-[color:var(--accent)]" : "w-2 bg-line"}`}
                />
              </button>
            ))}
          </div>

          <span className="hidden text-sm font-bold tabular-nums text-muted sm:block">
            {String(current + 1).padStart(2, "0")}
            <span className="mx-1 text-line">/</span>
            {String(total).padStart(2, "0")}
          </span>
          <button
            type="button"
            onClick={prev}
            aria-label="Попередній слайд"
            className="grid h-11 w-11 place-items-center rounded-full border border-line-strong bg-white text-ink transition hover:border-[color:var(--accent)] hover:text-[color:var(--accent)]"
          >
            <ChevronLeft className="h-5 w-5" />
          </button>
          <button
            type="button"
            onClick={next}
            aria-label="Наступний слайд"
            className="grid h-11 w-11 place-items-center rounded-full border border-line-strong bg-white text-ink transition hover:border-[color:var(--accent)] hover:text-[color:var(--accent)]"
          >
            <ChevronRight className="h-5 w-5" />
          </button>
        </div>
      )}
    </section>
  );
}
