import { describe, expect, it } from "vitest";

import type {
  AdminOrderOut,
  CustomerEventOut,
  OrderAnniversaryOut,
} from "@/shared/api/admin";

import {
  buildGreetingText,
  draftFromOrder,
  draftFromSuggestion,
  eventTypeLabel,
  filterSuggestions,
  formatDaysUntil,
  groupUpcomingEvents,
  kyivToday,
  messengerLinks,
  needsConsent,
} from "../customerEvents";

function event(overrides: Partial<CustomerEventOut> = {}): CustomerEventOut {
  return {
    id: "e1",
    customer_name: "Олена",
    customer_phone: "+380931112233",
    event_type: "birthday_adult",
    title: "ДН Олени",
    event_date: "2020-12-20",
    repeats_yearly: true,
    reminder_days: 7,
    note: "",
    consent_confirmed_at: null,
    source_order_id: null,
    source_order_number: null,
    source_order_total_kopecks: null,
    source_items_summary: "",
    next_occurrence: "2026-12-20",
    days_until: 5,
    is_due: true,
    status: "new",
    last_action_at: null,
    created_at: "2026-12-15T10:00:00Z",
    updated_at: "2026-12-15T10:00:00Z",
    ...overrides,
  };
}

function anniversary(
  overrides: Partial<OrderAnniversaryOut> = {}
): OrderAnniversaryOut {
  return {
    order_number: 1042,
    customer_name: "Олена",
    customer_phone: "+380931112233",
    original_date: "2025-12-20",
    anniversary_date: "2026-12-20",
    days_until: 5,
    years_ago: 1,
    total_kopecks: 125_000,
    items_summary: "Арка рожева × 1",
    ...overrides,
  };
}

describe("labels", () => {
  it("names every event type in Ukrainian", () => {
    expect(eventTypeLabel("birthday_child")).toBe("ДН дитини");
    expect(eventTypeLabel("birthday_adult")).toBe("ДН дорослого");
    expect(eventTypeLabel("holiday")).toBe("Свято");
    expect(eventTypeLabel("other")).toBe("Інше");
  });

  it("formats days until the event", () => {
    expect(formatDaysUntil(0)).toBe("Сьогодні");
    expect(formatDaysUntil(1)).toBe("Завтра");
    expect(formatDaysUntil(12)).toBe("Через 12 дн.");
    expect(formatDaysUntil(null)).toBe("Минуло");
  });

  it("asks for consent only for a child birthday", () => {
    expect(needsConsent("birthday_child")).toBe(true);
    expect(needsConsent("holiday")).toBe(false);
  });
});

describe("groupUpcomingEvents", () => {
  it("splits by week and keeps empty groups out", () => {
    const groups = groupUpcomingEvents([
      event({ id: "a", days_until: 0 }),
      event({ id: "b", days_until: 7 }),
      event({ id: "c", days_until: 8 }),
      event({ id: "d", days_until: 30 }),
    ]);
    expect(groups.map((g) => [g.title, g.events.map((e) => e.id)])).toEqual([
      ["Цього тижня", ["a", "b"]],
      ["Наступного тижня", ["c"]],
      ["Пізніше", ["d"]],
    ]);
    expect(groupUpcomingEvents([event({ days_until: 20 })]).map((g) => g.title)).toEqual([
      "Пізніше",
    ]);
  });
});

describe("filterSuggestions", () => {
  it("hides a suggestion with the same phone and month/day as an event", () => {
    const kept = anniversary({ order_number: 2, customer_phone: "+380671234567" });
    expect(
      filterSuggestions(
        [anniversary(), kept, anniversary({ order_number: 3, anniversary_date: "2026-12-21" })],
        [event()]
      ).map((s) => s.order_number)
    ).toEqual([2, 3]);
  });
});

describe("drafts", () => {
  const order = {
    id: "o1",
    number: 1042,
    customer_name: "Олена",
    customer_phone: "+380931112233",
    delivery_date: "2026-12-20",
    total_kopecks: 125_000,
    items: [
      { product_id: "p1", product_name: "Арка рожева", unit_price_kopecks: 100_000, quantity: 1, total_kopecks: 100_000 },
      { product_id: "p2", product_name: "Цифра 5", unit_price_kopecks: 25_000, quantity: 1, total_kopecks: 25_000 },
    ],
  } as AdminOrderOut;

  it("prefills contact, delivery date and the order snapshot", () => {
    expect(draftFromOrder(order, "2026-12-15")).toMatchObject({
      customer_name: "Олена",
      customer_phone: "+380931112233",
      event_date: "2026-12-20",
      source_order_id: "o1",
      source_order_number: 1042,
      source_order_total_kopecks: 125_000,
      source_items_summary: "Арка рожева × 1, Цифра 5 × 1",
      reminder_days: 7,
      repeats_yearly: true,
    });
  });

  it("falls back to today when the order has no delivery date", () => {
    expect(draftFromOrder({ ...order, delivery_date: null }, "2026-12-15").event_date).toBe(
      "2026-12-15"
    );
  });

  it("prefills a suggestion with its original order date", () => {
    expect(draftFromSuggestion(anniversary())).toMatchObject({
      customer_phone: "+380931112233",
      event_date: "2025-12-20",
      source_order_number: 1042,
      source_items_summary: "Арка рожева × 1",
    });
  });
});

describe("messages", () => {
  it("builds a greeting with the past order", () => {
    const text = buildGreetingText(event({ source_items_summary: "Арка × 1" }));
    expect(text).toContain("Олена");
    expect(text).toContain("ДН Олени");
    expect(text).toContain("Арка × 1");
  });

  it("builds Viber and Telegram links with the text", () => {
    const links = messengerLinks("+380931112233", "Привіт!");
    expect(links.viber).toBe("viber://chat?number=%2B380931112233&draft=%D0%9F%D1%80%D0%B8%D0%B2%D1%96%D1%82!");
    expect(links.telegram).toBe("https://t.me/+380931112233?text=%D0%9F%D1%80%D0%B8%D0%B2%D1%96%D1%82!");
  });
});

describe("kyivToday", () => {
  it("uses the Kyiv calendar day", () => {
    expect(kyivToday(new Date("2026-12-15T22:30:00Z"))).toBe("2026-12-16");
    expect(kyivToday(new Date("2026-12-15T10:00:00Z"))).toBe("2026-12-15");
  });
});
