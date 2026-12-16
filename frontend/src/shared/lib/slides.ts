/**
 * Home slider helpers (specs/018-home-slider): colour tones, the `*accent*` markup and
 * turning an active holiday campaign (specs/017) into the first slide.
 */
import type {
  BannerImageOut,
  BannerLayout,
  BannerTheme,
  HomeBannerOut,
  HomeSlideOut,
  ProductOut,
  SlideTone,
} from "@/shared/api/storefront";

/** Holiday campaigns add two tones of their own; admins pick only the soft five. */
export type SlideToneName = SlideTone | "berry" | "night";

export interface ToneStyle {
  /** Panel background (soft diagonal gradient). */
  background: string;
  /** Headline and button colour. */
  ink: string;
  /** Accent words, eyebrow and progress bar. */
  accent: string;
  /** Three balloon colours for the decoration. */
  balloons: [string, string, string];
  dark: boolean;
}

export const SLIDE_TONES: Record<SlideToneName, ToneStyle> = {
  blush: {
    background: "linear-gradient(135deg, #fff6f5 0%, #fae4e4 48%, #f3d0d5 100%)",
    ink: "#4f2a33",
    // Accents are dark enough for the 14px eyebrow on the white/75 pill and for the
    // large accent word on the darkest gradient stop (WCAG AA, contrast.test.ts).
    accent: "#924657",
    balloons: ["#f2b6c1", "#e797a9", "#fde3e7"],
    dark: false,
  },
  lavender: {
    background: "linear-gradient(135deg, #faf7fe 0%, #ede5f8 50%, #ddd0f1 100%)",
    ink: "#3b2b55",
    accent: "#6b4e97",
    balloons: ["#cfbcf0", "#b39be0", "#f0e8fc"],
    dark: false,
  },
  peach: {
    background: "linear-gradient(135deg, #fff9f3 0%, #fde7d8 50%, #f8d2bd 100%)",
    ink: "#55301f",
    accent: "#914b37",
    balloons: ["#f7c3a8", "#f1a487", "#feeadf"],
    dark: false,
  },
  sky: {
    background: "linear-gradient(135deg, #f5f9fd 0%, #e2edf7 50%, #cfe0f1 100%)",
    ink: "#1f3a52",
    accent: "#3e6686",
    balloons: ["#bad5ee", "#9bc1e5", "#e8f2fb"],
    dark: false,
  },
  cream: {
    background: "linear-gradient(135deg, #fffbf4 0%, #f7ecdb 50%, #eedfc6 100%)",
    ink: "#4a3720",
    accent: "#7e5e2d",
    balloons: ["#eed5aa", "#e2bf86", "#faf0de"],
    dark: false,
  },
  berry: {
    background: "linear-gradient(135deg, #fff3f4 0%, #fad7dc 50%, #f1b6c0 100%)",
    ink: "#5a1426",
    accent: "#b3243f",
    balloons: ["#ef9aaa", "#d9475f", "#fde0e5"],
    dark: false,
  },
  night: {
    background: "linear-gradient(135deg, #2a2236 0%, #3a2c4b 55%, #4c3a5e 100%)",
    ink: "#ffffff",
    accent: "#f3c4d3",
    balloons: ["#e7c27a", "#f3c4d3", "#b9a3dc"],
    dark: true,
  },
};

export const SLIDE_TONE_LABELS: Record<SlideTone, string> = {
  blush: "Пудрова",
  lavender: "Лавандова",
  peach: "Персикова",
  sky: "Небесна",
  cream: "Вершкова",
};

export function toneStyle(tone: string): ToneStyle {
  return SLIDE_TONES[tone as SlideToneName] ?? SLIDE_TONES.blush;
}

/** Holiday colour presets → slider tones. */
const THEME_TONES: Record<BannerTheme, SlideToneName> = {
  rose: "blush",
  red: "berry",
  gold: "cream",
  dark: "night",
};

export interface AccentPart {
  text: string;
  accent: boolean;
}

/**
 * `Кульки, що *закохують*` → plain and accented parts. Only paired asterisks count;
 * a lone `*` stays as text, so nothing an admin types can break the layout.
 */
export function parseAccent(text: string): AccentPart[] {
  const parts: AccentPart[] = [];
  const pattern = /\*([^*\n]+)\*/g;
  let last = 0;
  for (const match of text.matchAll(pattern)) {
    const start = match.index ?? 0;
    if (start > last) parts.push({ text: text.slice(last, start), accent: false });
    parts.push({ text: match[1], accent: true });
    last = start + match[0].length;
  }
  if (last < text.length) parts.push({ text: text.slice(last), accent: false });
  return parts.length ? parts : [{ text, accent: false }];
}

/** Headline without the accent markup (alt texts, aria labels, tab names). */
export function plainText(text: string): string {
  return parseAccent(text)
    .map((p) => p.text)
    .join("");
}

/** What the slider draws; one shape for evergreen slides and the holiday campaign. */
export interface SlideView {
  key: string;
  eyebrow: string;
  headline: string;
  subtitle: string;
  ctaLabel: string;
  ctaUrl: string;
  cta2Label: string;
  cta2Url: string;
  image: BannerImageOut | null;
  imageMobile: BannerImageOut | null;
  imageAlt: string;
  tone: SlideToneName;
  /** Set for the holiday slide: CTA clicks are attributed to the campaign. */
  campaignId: string | null;
  layout?: BannerLayout;
}

export function slideToView(slide: HomeSlideOut): SlideView {
  return {
    key: slide.id,
    eyebrow: slide.eyebrow,
    headline: slide.headline,
    subtitle: slide.subtitle,
    ctaLabel: slide.cta_label,
    ctaUrl: slide.cta_url,
    cta2Label: "",
    cta2Url: "",
    image: slide.image,
    imageMobile: slide.image_mobile,
    imageAlt: slide.image_alt || plainText(slide.headline),
    tone: slide.tone,
    campaignId: null,
  };
}

/**
 * The active holiday campaign as the first slide. Holiday presets carry no photo, so the
 * campaign photo is used when there is one, otherwise the first showcase product photo.
 */
export function campaignToView(banner: HomeBannerOut, showcase: ProductOut[]): SlideView | null {
  if (banner.campaign_id === null || !banner.headline.trim()) return null;
  const productPhoto = showcase.find((p) => p.images.length > 0)?.images[0] ?? null;
  const collectionUrl =
    banner.layout === "collection" && banner.tag_slug ? `/kulky/${banner.tag_slug}` : "/kulky";
  return {
    key: `campaign-${banner.campaign_id}`,
    eyebrow: "Святкова пропозиція",
    headline: banner.headline,
    subtitle: banner.subtitle,
    ctaLabel: banner.cta_label || "Обрати кульки",
    ctaUrl: banner.cta_label ? banner.cta_url : collectionUrl,
    cta2Label: banner.cta2_label,
    cta2Url: banner.cta2_url,
    image: banner.image ?? productPhoto,
    imageMobile: banner.image_mobile,
    imageAlt: banner.image ? banner.image_alt || banner.headline : banner.headline,
    tone: THEME_TONES[banner.theme] ?? "blush",
    campaignId: banner.campaign_id,
    layout: banner.layout,
  };
}

/** Holiday first, then the evergreen slides in the admin's order. */
export function buildSlides(
  slides: HomeSlideOut[],
  banner: HomeBannerOut,
  showcase: ProductOut[],
): SlideView[] {
  const holiday = campaignToView(banner, showcase);
  const views = slides.map(slideToView);
  return holiday ? [holiday, ...views] : views;
}

/** Short tab caption: the eyebrow, or the headline cut to a few words. */
export function slideTabLabel(slide: SlideView): string {
  if (slide.eyebrow.trim()) return slide.eyebrow.trim();
  const words = plainText(slide.headline).split(/\s+/);
  return words.length > 3 ? `${words.slice(0, 3).join(" ")}…` : words.join(" ");
}

/** Autoplay step in ms; long enough to read a headline and a subtitle. */
export const SLIDE_INTERVAL_MS = 6500;

/**
 * Whether a slide's photo should be in the DOM. All slides share one grid cell, so
 * rendering every photo made the browser fetch all of them while only one was visible.
 * The active slide plus its two neighbours keep the cross-fade smooth.
 */
export function shouldLoadSlidePhoto(index: number, current: number, total: number): boolean {
  if (total <= 0) return false;
  if (total <= 3) return true;
  const distance = Math.abs(index - current);
  return Math.min(distance, total - distance) <= 1;
}
