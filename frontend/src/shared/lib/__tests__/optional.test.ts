import { describe, expect, it } from "vitest";

import { optional } from "../optional";

describe("optional", () => {
  it("returns the loaded value when the call succeeds", async () => {
    expect(await optional(async () => [1, 2], [])).toEqual([1, 2]);
  });

  it("returns the fallback when the loader throws (API 500 must not kill the page)", async () => {
    const failing = async () => {
      throw new Error("API /api/v1/works answered 500");
    };
    expect(await optional(failing, [])).toEqual([]);
  });

  it("returns the fallback when the network is unreachable", async () => {
    expect(await optional(() => Promise.reject(new TypeError("fetch failed")), null)).toBeNull();
  });

  it("keeps a successful empty result distinct from a failure", async () => {
    expect(await optional(async () => [], ["fallback"])).toEqual([]);
  });
});
