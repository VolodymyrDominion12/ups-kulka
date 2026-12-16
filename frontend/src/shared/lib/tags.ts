/**
 * Tag ordering and grouping for the catalogue chips. Pure logic lives in `shared/lib`
 * so widgets stay presentational and the rules are testable (frontend/AGENTS.md).
 */
import type { TagOut } from "@/shared/api/storefront";

const ORDER = ["recipient", "occasion", "age", "type", "theme", "color"];

export interface TagGroupSection<T extends TagOut = TagOut> {
  id: string;
  shortLabel: string;
  label: string;
  groups: string[];
  items: T[];
}

const GROUP_DEFS: Omit<TagGroupSection, "items">[] = [
  {
    id: "occasion",
    shortLabel: "Кому та свято",
    label: "Кому та на яке свято",
    groups: ["recipient", "occasion", "age"],
  },
  {
    id: "theme",
    shortLabel: "Формат і тематика",
    label: "Формат та тематика",
    groups: ["type", "theme"],
  },
  {
    id: "color",
    shortLabel: "Колір кульок",
    label: "Колір кульок",
    groups: ["color"],
  },
];

export function sortTags<T extends TagOut>(tags: readonly T[]): T[] {
  return [...tags].sort(
    (a, b) => ORDER.indexOf(a.group) - ORDER.indexOf(b.group) || a.name.localeCompare(b.name, "uk"),
  );
}

export function groupTagSections<T extends TagOut>(tags: readonly T[]): TagGroupSection<T>[] {
  const sorted = sortTags(tags);
  return GROUP_DEFS.map((def) => ({
    ...def,
    items: sorted.filter((t) => def.groups.includes(t.group)),
  })).filter((section) => section.items.length > 0);
}
