/**
 * Pure client-side helpers for "Наші роботи" (specs/021-our-works).
 */

import type { WorkOut } from "@/shared/api/admin";

export const WORK_TITLE_MAX = 160;
export const WORK_DESCRIPTION_MAX = 2000;
export const WORK_MAX_IMAGES = 10;
export const WORK_MAX_PRODUCTS = 20;

export interface WorkFormInput {
  title: string;
  description: string;
  mediaIds: string[];
  productIds: string[];
}

export function validateWorkForm(input: WorkFormInput): string | null {
  const title = input.title.trim();
  if (!title) return "Вкажіть назву роботи";
  if (title.length > WORK_TITLE_MAX) {
    return `Назва роботи не може перевищувати ${WORK_TITLE_MAX} символів`;
  }
  if (input.description.trim().length > WORK_DESCRIPTION_MAX) {
    return `Опис не може перевищувати ${WORK_DESCRIPTION_MAX} символів`;
  }
  if (input.mediaIds.length === 0) {
    return "Додайте хоча б одне фото роботи";
  }
  if (input.mediaIds.length > WORK_MAX_IMAGES) {
    return `Максимум ${WORK_MAX_IMAGES} фото на одну роботу`;
  }
  if (input.productIds.length > WORK_MAX_PRODUCTS) {
    return `Максимум ${WORK_MAX_PRODUCTS} пов'язаних товарів`;
  }
  return null;
}

export function toggleLinkedProduct(
  selectedIds: readonly string[],
  productId: string,
  max = WORK_MAX_PRODUCTS,
): string[] {
  if (selectedIds.includes(productId)) {
    return selectedIds.filter((id) => id !== productId);
  }
  if (selectedIds.length >= max) {
    return [...selectedIds];
  }
  return [...selectedIds, productId];
}

export type WorkVisibilityFilter = "all" | "active" | "draft";

export function filterAdminWorks(
  works: readonly WorkOut[],
  opts: { q: string; visibility: WorkVisibilityFilter },
): WorkOut[] {
  const needle = opts.q.trim().toLowerCase();
  return works.filter((work) => {
    if (opts.visibility === "active" && !work.is_active) return false;
    if (opts.visibility === "draft" && work.is_active) return false;
    if (!needle) return true;
    const inTitle = work.title.toLowerCase().includes(needle);
    const inDesc = work.description.toLowerCase().includes(needle);
    const inProducts = work.products.some((p) => p.name.toLowerCase().includes(needle));
    return inTitle || inDesc || inProducts;
  });
}
