/** Customer holiday calendar: pure helpers (specs/019-customer-holidays). */

import type {
  AdminOrderOut,
  CreateCustomerEventInput,
  CustomerEventOut,
  CustomerEventType,
  OrderAnniversaryOut,
  ReminderDays,
} from "@/shared/api/admin";

export const EVENT_TYPES: CustomerEventType[] = [
  "birthday_child",
  "birthday_adult",
  "holiday",
  "other",
];

export const REMINDER_OPTIONS: ReminderDays[] = [3, 7, 14, 30];
export const DEFAULT_REMINDER_DAYS: ReminderDays = 7;

const TYPE_LABELS: Record<CustomerEventType, string> = {
  birthday_child: "ДН дитини",
  birthday_adult: "ДН дорослого",
  holiday: "Свято",
  other: "Інше",
};

export function eventTypeLabel(type: CustomerEventType): string {
  return TYPE_LABELS[type];
}

/** The child's name and birthday are stored only with the customer's consent. */
export function needsConsent(type: CustomerEventType): boolean {
  return type === "birthday_child";
}

export function formatDaysUntil(days: number | null): string {
  if (days === null) return "Минуло";
  if (days === 0) return "Сьогодні";
  if (days === 1) return "Завтра";
  return `Через ${days} дн.`;
}

export interface UpcomingGroup {
  title: string;
  events: CustomerEventOut[];
}

const GROUPS: { title: string; maxDays: number }[] = [
  { title: "Цього тижня", maxDays: 7 },
  { title: "Наступного тижня", maxDays: 14 },
  { title: "Пізніше", maxDays: Number.POSITIVE_INFINITY },
];

/** Upcoming events (already sorted by date) grouped into weeks; empty groups are dropped. */
export function groupUpcomingEvents(events: CustomerEventOut[]): UpcomingGroup[] {
  const groups = GROUPS.map((g) => ({ title: g.title, events: [] as CustomerEventOut[] }));
  for (const event of events) {
    const days = event.days_until ?? Number.POSITIVE_INFINITY;
    const index = GROUPS.findIndex((g) => days <= g.maxDays);
    groups[index].events.push(event);
  }
  return groups.filter((g) => g.events.length > 0);
}

function monthDay(isoDate: string): string {
  return isoDate.slice(5, 10);
}

/** Auto-radar suggestions that are not already an explicit event (same phone + month/day). */
export function filterSuggestions(
  suggestions: OrderAnniversaryOut[],
  events: CustomerEventOut[]
): OrderAnniversaryOut[] {
  const taken = new Set(
    events.map((e) => `${e.customer_phone}|${monthDay(e.next_occurrence ?? e.event_date)}`)
  );
  return suggestions.filter(
    (s) => !taken.has(`${s.customer_phone}|${monthDay(s.anniversary_date)}`)
  );
}

function baseDraft(): Pick<
  CreateCustomerEventInput,
  "event_type" | "title" | "repeats_yearly" | "reminder_days" | "note" | "consent_confirmed"
> {
  return {
    event_type: "birthday_child",
    title: "",
    repeats_yearly: true,
    reminder_days: DEFAULT_REMINDER_DAYS,
    note: "",
    consent_confirmed: false,
  };
}

export function itemsSummary(order: Pick<AdminOrderOut, "items">): string {
  return order.items.map((i) => `${i.product_name} × ${i.quantity}`).join(", ");
}

/** Form prefilled from an order card: contact, delivery date (or today), order snapshot. */
export function draftFromOrder(
  order: AdminOrderOut,
  today: string
): CreateCustomerEventInput {
  return {
    ...baseDraft(),
    customer_name: order.customer_name,
    customer_phone: order.customer_phone,
    event_date: order.delivery_date ?? today,
    source_order_id: order.id,
    source_order_number: order.number,
    source_order_total_kopecks: order.total_kopecks,
    source_items_summary: itemsSummary(order),
  };
}

/** Form prefilled from an auto-radar suggestion (last year's order). */
export function draftFromSuggestion(s: OrderAnniversaryOut): CreateCustomerEventInput {
  return {
    ...baseDraft(),
    customer_name: s.customer_name,
    customer_phone: s.customer_phone,
    event_date: s.original_date,
    source_order_number: s.order_number,
    source_order_total_kopecks: s.total_kopecks,
    source_items_summary: s.items_summary,
  };
}

/** Empty form for an event added by hand. */
export function emptyDraft(today: string): CreateCustomerEventInput {
  return { ...baseDraft(), customer_name: "", customer_phone: "", event_date: today };
}

export function buildGreetingText(event: CustomerEventOut): string {
  const past = event.source_items_summary
    ? ` Минулого разу ви обирали: ${event.source_items_summary}.`
    : "";
  return (
    `Вітаємо, ${event.customer_name}! 🎈 Незабаром ${event.title}.` +
    `${past} Підготувати для вас святкову композицію з кульок?`
  );
}

export function messengerLinks(
  phone: string,
  text: string
): { viber: string; telegram: string } {
  const digits = phone.replace(/\D/g, "");
  const message = encodeURIComponent(text);
  return {
    viber: `viber://chat?number=%2B${digits}&draft=${message}`,
    telegram: `https://t.me/+${digits}?text=${message}`,
  };
}

/** Calendar date in Kyiv as YYYY-MM-DD (the shop's day, whatever the device time zone). */
export function kyivToday(now: Date = new Date()): string {
  return now.toLocaleDateString("sv-SE", { timeZone: "Europe/Kyiv" });
}
