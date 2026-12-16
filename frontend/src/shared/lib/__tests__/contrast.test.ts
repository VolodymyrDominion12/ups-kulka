import { describe, expect, it } from "vitest";

import { SLIDE_TONES, type SlideToneName } from "../slides";
import {
  composite,
  contrastRatio,
  passesLargeText,
  passesNormalText,
  passesUiBoundary,
} from "../contrast";

/** Mirrors frontend/src/app/globals.css and tailwind.config.ts. */
const TOKENS = {
  accent: "#f2b6c1",
  accentSoft: "#fde8ec",
  rose: "#c97b8f",
  roseDeep: "#a3566b",
  /** Text on accent-soft chips and links; darker than rose-deep to reach 4.5:1. */
  chipInk: "#9c4f63",
  /** Sale badge background with white 13px text. */
  badge: "#ad5f73",
  ink: "#4f2a33",
  muted: "#7f6872",
  line: "#f3e0e6",
  lineStrong: "#a97f8e",
  surface: "#fffafb",
  white: "#ffffff",
} as const;

describe("contrast maths", () => {
  it("matches known WCAG values", () => {
    expect(contrastRatio("#000000", "#ffffff")).toBeCloseTo(21, 5);
    expect(contrastRatio("#ffffff", "#ffffff")).toBeCloseTo(1, 5);
    expect(contrastRatio("#7f6872", "#ffffff")).toBeCloseTo(5.09, 1);
  });

  it("is symmetric", () => {
    expect(contrastRatio("#a3566b", "#ffffff")).toBeCloseTo(
      contrastRatio("#ffffff", "#a3566b"),
      10,
    );
  });

  it("composites a translucent layer over its background", () => {
    expect(composite("#000000", "#ffffff", 0.5)).toBe("#808080");
    expect(composite("#ffffff", "#f3d0d5", 0.75)).toBe("#fcf3f5");
  });
});

describe("storefront palette passes WCAG AA", () => {
  it("keeps body and secondary text readable", () => {
    expect(passesNormalText(TOKENS.ink, TOKENS.white)).toBe(true);
    expect(passesNormalText(TOKENS.muted, TOKENS.white)).toBe(true);
    expect(passesNormalText(TOKENS.muted, TOKENS.surface)).toBe(true);
  });

  it("keeps the primary button readable", () => {
    expect(passesNormalText(TOKENS.white, TOKENS.roseDeep)).toBe(true);
  });

  it("keeps the 13px sale badge readable (was 3.13:1 on --rose)", () => {
    expect(passesNormalText(TOKENS.white, TOKENS.badge)).toBe(true);
    // The old pairing is kept here as a regression guard.
    expect(passesNormalText(TOKENS.white, TOKENS.rose)).toBe(false);
  });

  it("keeps chip labels readable on accent-soft (was 4.37:1 with rose-deep)", () => {
    expect(passesNormalText(TOKENS.chipInk, TOKENS.accentSoft)).toBe(true);
    expect(passesNormalText(TOKENS.chipInk, TOKENS.white)).toBe(true);
    expect(passesNormalText(TOKENS.roseDeep, TOKENS.accentSoft)).toBe(false);
  });

  it("gives interactive borders a visible boundary (line alone is 1.26:1)", () => {
    expect(passesUiBoundary(TOKENS.lineStrong, TOKENS.white)).toBe(true);
    expect(passesUiBoundary(TOKENS.lineStrong, TOKENS.surface)).toBe(true);
    expect(passesUiBoundary(TOKENS.line, TOKENS.white)).toBe(false);
  });

  it("keeps the mobile bottom bars readable over any page background (spec 023)", () => {
    // The bars are white/95 over the page; the worst case is the pastel footer.
    for (const page of [TOKENS.white, TOKENS.accentSoft, "#e6dcf5"]) {
      const bar = composite(TOKENS.white, page, 0.95);
      expect(passesNormalText(TOKENS.muted, bar)).toBe(true); // inactive tab, 11px
      expect(passesNormalText(TOKENS.roseDeep, bar)).toBe(true); // active tab
      // The top border separates the bar from the page, so it is measured against
      // the bar surface it outlines (WCAG 1.4.11), not against the page behind it.
      expect(passesUiBoundary(TOKENS.lineStrong, bar)).toBe(true);
    }
    expect(passesNormalText(TOKENS.white, TOKENS.roseDeep)).toBe(true); // buy button
    expect(passesNormalText(TOKENS.chipInk, TOKENS.accentSoft)).toBe(true); // «У кошику: N»
  });
});

describe("slider tones pass WCAG AA on every gradient stop", () => {
  const evergreen: SlideToneName[] = ["blush", "lavender", "peach", "sky", "cream"];

  /** Gradient stops of each tone, parsed from its `background` CSS. */
  function stops(tone: SlideToneName): string[] {
    return SLIDE_TONES[tone].background.match(/#[0-9a-f]{6}/gi) ?? [];
  }

  it.each(evergreen)("%s: eyebrow (14px bold) on the white/75 pill", (tone) => {
    const { accent } = SLIDE_TONES[tone];
    for (const stop of stops(tone)) {
      const pill = composite("#ffffff", stop, 0.75);
      expect(passesNormalText(accent, pill)).toBe(true);
    }
  });

  it.each(evergreen)("%s: large accent word directly on the gradient", (tone) => {
    const { accent } = SLIDE_TONES[tone];
    for (const stop of stops(tone)) {
      expect(passesLargeText(accent, stop)).toBe(true);
    }
  });

  it.each(evergreen)("%s: headline ink stays readable", (tone) => {
    const { ink } = SLIDE_TONES[tone];
    for (const stop of stops(tone)) {
      expect(passesNormalText(ink, stop)).toBe(true);
    }
  });

  it("parses three stops per tone (guards the test itself)", () => {
    for (const tone of evergreen) expect(stops(tone)).toHaveLength(3);
  });
});
