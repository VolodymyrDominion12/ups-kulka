import { describe, expect, it } from "vitest";

import {
  DEFAULT_HOME_BANNER,
  type HomeBannerOut,
  type HomeSlideOut,
  type ProductOut,
} from "@/shared/api/storefront";

import {
  buildSlides,
  campaignToView,
  parseAccent,
  plainText,
  slideTabLabel,
  SLIDE_TONES,
  toneStyle,
} from "../slides";

const IMAGE = { url_prefix: "/m/a", blur_data_url: "", width: 800, height: 1200, variants: {} };

const SLIDE: HomeSlideOut = {
  id: "s1",
  eyebrow: "Для неї",
  headline: "Кульки, що *закохують*",
  subtitle: "",
  cta_label: "Обрати",
  cta_url: "/kulky/dlia-nei",
  image: IMAGE,
  image_mobile: null,
  image_alt: "",
  tone: "lavender",
};

const CAMPAIGN: HomeBannerOut = {
  ...DEFAULT_HOME_BANNER,
  campaign_id: "c1",
  theme: "red",
  headline: "З Днем Валентина!",
};

const PRODUCT = { images: [{ ...IMAGE, media_id: "m", position: 0 }] } as unknown as ProductOut;

describe("slider helpers", () => {
  it("splits *accent* words", () => {
    expect(parseAccent("Кульки, що *закохують* назавжди")).toEqual([
      { text: "Кульки, що ", accent: false },
      { text: "закохують", accent: true },
      { text: " назавжди", accent: false },
    ]);
    expect(parseAccent("без акценту")).toEqual([{ text: "без акценту", accent: false }]);
    expect(parseAccent("1 * 2 = 2")).toEqual([{ text: "1 * 2 = 2", accent: false }]);
    expect(plainText("*Ніжно* з любов'ю")).toBe("Ніжно з любов'ю");
  });

  it("falls back to blush for an unknown tone", () => {
    expect(toneStyle("neon")).toBe(SLIDE_TONES.blush);
  });

  it("puts an active holiday campaign first, with a product photo when it has none", () => {
    const views = buildSlides([SLIDE], CAMPAIGN, [PRODUCT]);
    expect(views.map((v) => v.key)).toEqual(["campaign-c1", "s1"]);
    expect(views[0].tone).toBe("berry");
    expect(views[0].image).toBe(PRODUCT.images[0]);
    expect(views[0].ctaUrl).toBe("/kulky");
    expect(views[1].imageAlt).toBe("Кульки, що закохують");
  });

  it("skips the campaign when none is active", () => {
    expect(campaignToView(DEFAULT_HOME_BANNER, [])).toBeNull();
    expect(buildSlides([SLIDE], DEFAULT_HOME_BANNER, []).length).toBe(1);
  });

  it("names tabs by eyebrow or the first words", () => {
    const [view] = buildSlides([SLIDE], DEFAULT_HOME_BANNER, []);
    expect(slideTabLabel(view)).toBe("Для неї");
    expect(slideTabLabel({ ...view, eyebrow: "", headline: "Один *два* три чотири" })).toBe(
      "Один два три…",
    );
  });
});
