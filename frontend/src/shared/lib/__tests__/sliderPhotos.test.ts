import { describe, expect, it } from "vitest";

import { shouldLoadSlidePhoto } from "../slides";

describe("shouldLoadSlidePhoto", () => {
  it("loads the active slide and its immediate neighbours only", () => {
    // 5 slides used to load all 5 photos (~153 KB) while one was visible.
    expect(shouldLoadSlidePhoto(0, 0, 5)).toBe(true);
    expect(shouldLoadSlidePhoto(1, 0, 5)).toBe(true);
    expect(shouldLoadSlidePhoto(4, 0, 5)).toBe(true); // wraps backwards
    expect(shouldLoadSlidePhoto(2, 0, 5)).toBe(false);
    expect(shouldLoadSlidePhoto(3, 0, 5)).toBe(false);
  });

  it("wraps around the last slide", () => {
    expect(shouldLoadSlidePhoto(0, 4, 5)).toBe(true);
    expect(shouldLoadSlidePhoto(3, 4, 5)).toBe(true);
    expect(shouldLoadSlidePhoto(2, 4, 5)).toBe(false);
  });

  it("loads everything when there are three or fewer slides", () => {
    for (const total of [1, 2, 3]) {
      for (let i = 0; i < total; i++) {
        expect(shouldLoadSlidePhoto(i, 0, total)).toBe(true);
      }
    }
  });

  it("never loads a photo for an empty slider", () => {
    expect(shouldLoadSlidePhoto(0, 0, 0)).toBe(false);
  });
});
