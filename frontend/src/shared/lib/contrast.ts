/**
 * WCAG 2.1 contrast maths for the storefront palette. Pure functions so the
 * design tokens can be checked by a test instead of by eye (docs/design/conversion-plan.md, P9).
 */

/** Relative luminance of a `#rrggbb` colour (sRGB). */
export function relativeLuminance(hex: string): number {
  const value = hex.replace("#", "");
  const channels = [0, 2, 4].map((i) => parseInt(value.slice(i, i + 2), 16) / 255);
  const [r, g, b] = channels.map((c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

/** Contrast ratio between two colours, from 1 (identical) to 21 (black on white). */
export function contrastRatio(a: string, b: string): number {
  const la = relativeLuminance(a);
  const lb = relativeLuminance(b);
  const lighter = Math.max(la, lb);
  const darker = Math.min(la, lb);
  return (lighter + 0.05) / (darker + 0.05);
}

/** `fg` painted over `bg` at `alpha` (0..1), as an opaque colour. */
export function composite(fg: string, bg: string, alpha: number): string {
  const f = fg.replace("#", "");
  const b = bg.replace("#", "");
  const mix = [0, 2, 4].map((i) => {
    const top = parseInt(f.slice(i, i + 2), 16);
    const bottom = parseInt(b.slice(i, i + 2), 16);
    return Math.round(top * alpha + bottom * (1 - alpha));
  });
  return `#${mix.map((c) => c.toString(16).padStart(2, "0")).join("")}`;
}

/** WCAG AA thresholds. Large text is ≥ 24 px, or ≥ 18.66 px bold. */
export const CONTRAST_MIN = {
  normalText: 4.5,
  largeText: 3,
  /** Non-text UI boundaries: input borders, chip outlines, focus rings. */
  uiBoundary: 3,
} as const;

export function passesNormalText(fg: string, bg: string): boolean {
  return contrastRatio(fg, bg) >= CONTRAST_MIN.normalText;
}

export function passesLargeText(fg: string, bg: string): boolean {
  return contrastRatio(fg, bg) >= CONTRAST_MIN.largeText;
}

export function passesUiBoundary(fg: string, bg: string): boolean {
  return contrastRatio(fg, bg) >= CONTRAST_MIN.uiBoundary;
}
