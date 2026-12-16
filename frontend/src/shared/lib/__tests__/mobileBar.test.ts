import { describe, expect, it } from "vitest";

import { activeNavTab, resolveMobileBar } from "../mobileBar";

describe("resolveMobileBar", () => {
  it("shows the buy bar on a product page", () => {
    expect(resolveMobileBar("/tovar/yaskravi-ihry")).toBe("buy");
    expect(resolveMobileBar("/tovar/drakon-314")).toBe("buy");
  });

  it("shows navigation across the storefront", () => {
    for (const path of ["/", "/kulky", "/kulky/den-narodzhennia", "/dostavka", "/kontakty", "/pro-nas", "/nashi-roboty"]) {
      expect(resolveMobileBar(path)).toBe("nav");
    }
  });

  it("shows nothing where a bar would cover the form or confirmation", () => {
    for (const path of ["/koshyk", "/oformlennia", "/diakuiemo"]) {
      expect(resolveMobileBar(path)).toBe("none");
    }
  });

  it("leaves the admin its own navigation", () => {
    expect(resolveMobileBar("/admin")).toBe("none");
    expect(resolveMobileBar("/admin/orders")).toBe("none");
  });

  it("never returns two bars for one path (mutually exclusive by construction)", () => {
    const paths = ["/", "/kulky", "/tovar/x", "/koshyk", "/oformlennia", "/diakuiemo", "/admin"];
    for (const path of paths) {
      const bar = resolveMobileBar(path);
      expect(["buy", "nav", "none"]).toContain(bar);
      expect(bar === "buy" && path.startsWith("/tovar/")).toBe(bar === "buy");
    }
  });

  it("does not treat a prefix look-alike as a product page", () => {
    expect(resolveMobileBar("/tovar")).toBe("nav");
    expect(resolveMobileBar("/koshyk-something")).toBe("nav");
  });
});

describe("activeNavTab", () => {
  it("highlights the catalogue for the catalogue and its collections", () => {
    expect(activeNavTab("/kulky")).toBe("catalog");
    expect(activeNavTab("/kulky/dlia-nei")).toBe("catalog");
  });

  it("highlights cart and contacts on their pages", () => {
    expect(activeNavTab("/koshyk")).toBe("cart");
    expect(activeNavTab("/kontakty")).toBe("contact");
  });

  it("highlights nothing on the home page, a product page or info pages", () => {
    for (const path of ["/", "/tovar/x", "/dostavka", "/pro-nas", "/nashi-roboty"]) {
      expect(activeNavTab(path)).toBeNull();
    }
  });

  it("never marks search active (it is an action, not a section)", () => {
    const paths = ["/", "/kulky", "/kulky?q=дракон", "/koshyk", "/kontakty"];
    for (const path of paths) expect(activeNavTab(path)).not.toBe("search");
  });
});
