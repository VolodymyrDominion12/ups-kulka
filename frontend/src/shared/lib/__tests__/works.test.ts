import { describe, expect, it } from "vitest";
import type { WorkOut } from "@/shared/api/admin";
import {
  filterAdminWorks,
  toggleLinkedProduct,
  validateWorkForm,
  WORK_MAX_IMAGES,
} from "../works";

const sampleWork = (overrides: Partial<WorkOut> = {}): WorkOut => ({
  id: "w-1",
  slug: "fotozona-kyiv",
  title: "Фотозона в ресторані",
  description: "Рожеві кульки на рочок",
  is_active: true,
  created_at: "2026-12-16T10:00:00Z",
  updated_at: "2026-12-16T10:00:00Z",
  images: [],
  products: [
    {
      id: "p-1",
      slug: "fontan-1",
      name: "Ніжний фонтан",
      price_kopecks: 125000,
      is_active: true,
      cover_image: null,
    },
  ],
  ...overrides,
});

describe("works helpers", () => {
  it("validates required title and photos", () => {
    expect(
      validateWorkForm({ title: "  ", description: "", mediaIds: ["m1"], productIds: [] }),
    ).toContain("назву");
    expect(
      validateWorkForm({ title: "Робота", description: "", mediaIds: [], productIds: [] }),
    ).toContain("фото");
    expect(
      validateWorkForm({
        title: "Робота",
        description: "",
        mediaIds: Array.from({ length: WORK_MAX_IMAGES + 1 }, (_, i) => `m${i}`),
        productIds: [],
      }),
    ).toContain("Максимум");
    expect(
      validateWorkForm({ title: "Робота", description: "Опис", mediaIds: ["m1"], productIds: ["p1"] }),
    ).toBeNull();
  });

  it("toggles linked products respecting max limit", () => {
    expect(toggleLinkedProduct(["p1"], "p2", 2)).toEqual(["p1", "p2"]);
    expect(toggleLinkedProduct(["p1", "p2"], "p3", 2)).toEqual(["p1", "p2"]);
    expect(toggleLinkedProduct(["p1", "p2"], "p1", 2)).toEqual(["p2"]);
  });

  it("filters works by visibility and query including linked product names", () => {
    const works = [
      sampleWork({ id: "1", is_active: true }),
      sampleWork({ id: "2", title: "Чернетка", is_active: false, products: [] }),
    ];
    expect(filterAdminWorks(works, { q: "", visibility: "active" }).map((w) => w.id)).toEqual(["1"]);
    expect(filterAdminWorks(works, { q: "", visibility: "draft" }).map((w) => w.id)).toEqual(["2"]);
    expect(filterAdminWorks(works, { q: "фонтан", visibility: "all" }).map((w) => w.id)).toEqual(["1"]);
  });
});
