"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  CalendarPlus,
  Loader2,
  MessageCircle,
  Pencil,
  Phone,
  Search,
  Send,
  Trash2,
} from "lucide-react";

import {
  adminApi,
  type CustomerEventOut,
  type CustomerEventStatus,
  type CustomerEventType,
  formatMoneyUah,
  type OrderAnniversaryOut,
} from "@/shared/api/admin";
import {
  buildGreetingText,
  draftFromSuggestion,
  emptyDraft,
  EVENT_TYPES,
  eventTypeLabel,
  filterSuggestions,
  formatDaysUntil,
  groupUpcomingEvents,
  kyivToday,
  messengerLinks,
} from "@/shared/lib/customerEvents";
import { useAdminFeedback } from "@/shared/ui/AdminFeedback";

import { CustomerEventModal, type CustomerEventModalMode } from "./CustomerEventModal";

const UPCOMING_DAYS = 30;
const LIST_LIMIT = 100;

const STATUS_LABELS: Record<CustomerEventStatus, string> = {
  new: "Нове",
  contacted: "Звʼязалися",
  ordered: "Замовили",
  skipped: "Пропущено",
};

const STATUS_BADGES: Record<CustomerEventStatus, string> = {
  new: "bg-sky-100 text-sky-900",
  contacted: "bg-amber-100 text-amber-900",
  ordered: "bg-emerald-100 text-emerald-900",
  skipped: "bg-neutral-200 text-neutral-700",
};

const ACTIONS: { action: CustomerEventStatus; label: string }[] = [
  { action: "contacted", label: "Звʼязалися" },
  { action: "ordered", label: "Замовили" },
  { action: "skipped", label: "Пропустити" },
];

const MONTHS = [
  "Січень", "Лютий", "Березень", "Квітень", "Травень", "Червень",
  "Липень", "Серпень", "Вересень", "Жовтень", "Листопад", "Грудень",
];

const CHIP = "min-h-[40px] shrink-0 rounded-full px-3 text-xs font-bold";

type ViewMode = "upcoming" | "all";

interface EventCardProps {
  event: CustomerEventOut;
  onAction: (event: CustomerEventOut, action: CustomerEventStatus) => void;
  onEdit: (event: CustomerEventOut) => void;
  onDelete: (event: CustomerEventOut) => void;
}

function EventCard({ event, onAction, onEdit, onDelete }: EventCardProps) {
  const [confirmDelete, setConfirmDelete] = useState(false);
  const links = messengerLinks(event.customer_phone, buildGreetingText(event));
  const date = event.next_occurrence ?? event.event_date;

  return (
    <article className="rounded-3xl border border-line bg-white p-4 shadow-sm">
      <div className="flex flex-wrap items-center gap-1.5">
        <span className="rounded-full bg-rose-deep px-2.5 py-0.5 text-[11px] font-bold text-white">
          {formatDaysUntil(event.days_until)} · {date}
        </span>
        {event.is_due && event.status === "new" && (
          <span className="rounded-full bg-amber-400 px-2.5 py-0.5 text-[11px] font-bold text-ink">
            Час писати
          </span>
        )}
        <span
          className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold ${STATUS_BADGES[event.status]}`}
        >
          {STATUS_LABELS[event.status]}
        </span>
      </div>

      <h4 className="mt-2 break-words font-display text-sm font-bold text-ink">
        {event.title}
      </h4>
      <p className="mt-0.5 text-xs text-muted">
        {eventTypeLabel(event.event_type)} · {event.customer_name} ·{" "}
        {event.customer_phone}
      </p>
      {event.note && <p className="mt-1 break-words text-xs text-ink">📝 {event.note}</p>}
      {event.source_order_number && (
        <p className="mt-1 break-words text-xs text-muted">
          Замовлення №{event.source_order_number}
          {event.source_order_total_kopecks != null &&
            ` · ${formatMoneyUah(event.source_order_total_kopecks)}`}
          {event.source_items_summary && `: ${event.source_items_summary}`}
        </p>
      )}

      <div className="mt-3 flex flex-wrap gap-2 border-t border-line pt-3">
        <a
          href={`tel:${event.customer_phone}`}
          aria-label="Подзвонити"
          className="inline-flex min-h-[40px] min-w-[40px] items-center justify-center rounded-full border border-line bg-surface px-3 text-emerald-700"
        >
          <Phone className="h-4 w-4" />
        </a>
        <a
          href={links.viber}
          className="inline-flex min-h-[40px] items-center gap-1 rounded-full bg-purple-700 px-3 text-xs font-bold text-white"
        >
          <MessageCircle className="h-3.5 w-3.5" /> Viber
        </a>
        <a
          href={links.telegram}
          target="_blank"
          rel="noreferrer"
          className="inline-flex min-h-[40px] items-center gap-1 rounded-full bg-sky-600 px-3 text-xs font-bold text-white"
        >
          <Send className="h-3.5 w-3.5" /> TG
        </a>
        <button
          type="button"
          onClick={() => onEdit(event)}
          aria-label="Редагувати"
          className="ml-auto inline-flex min-h-[40px] min-w-[40px] items-center justify-center rounded-full border border-line bg-surface text-ink"
        >
          <Pencil className="h-4 w-4" />
        </button>
        <button
          type="button"
          onClick={() => setConfirmDelete(true)}
          aria-label="Видалити"
          className="inline-flex min-h-[40px] min-w-[40px] items-center justify-center rounded-full border border-line bg-surface text-rose-800"
        >
          <Trash2 className="h-4 w-4" />
        </button>
      </div>

      <div className="mt-2 flex flex-wrap gap-2">
        {ACTIONS.map(({ action, label }) => (
          <button
            key={action}
            type="button"
            onClick={() => onAction(event, action)}
            className={`${CHIP} ${
              event.status === action
                ? "bg-ink text-white"
                : "border border-line bg-surface text-ink"
            }`}
          >
            {label}
          </button>
        ))}
        {event.status !== "new" && (
          <button
            type="button"
            onClick={() => onAction(event, "new")}
            className={`${CHIP} border border-line bg-white text-muted`}
          >
            Нове
          </button>
        )}
      </div>

      {confirmDelete && (
        <div className="mt-3 rounded-2xl border border-rose-200 bg-rose-50 p-3 text-xs text-rose-950">
          Видалити свято «{event.title}»? Дані клієнта буде стерто повністю.
          <div className="mt-2 flex gap-2">
            <button
              type="button"
              onClick={() => {
                setConfirmDelete(false);
                onDelete(event);
              }}
              className={`${CHIP} bg-rose-800 text-white`}
            >
              Так, видалити
            </button>
            <button
              type="button"
              onClick={() => setConfirmDelete(false)}
              className={`${CHIP} border border-line bg-white text-ink`}
            >
              Скасувати
            </button>
          </div>
        </div>
      )}
    </article>
  );
}

export function CustomerEventsPanel() {
  const { run } = useAdminFeedback();
  const [view, setView] = useState<ViewMode>("upcoming");
  const [typeFilter, setTypeFilter] = useState<CustomerEventType | "">("");
  const [monthFilter, setMonthFilter] = useState<number | "">("");
  const [query, setQuery] = useState("");
  const [upcoming, setUpcoming] = useState<CustomerEventOut[]>([]);
  const [suggestions, setSuggestions] = useState<OrderAnniversaryOut[]>([]);
  const [allEvents, setAllEvents] = useState<CustomerEventOut[]>([]);
  const [allTotal, setAllTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [modal, setModal] = useState<CustomerEventModalMode | null>(null);

  const loadUpcoming = useCallback(async () => {
    const [events, anniversaries] = await Promise.all([
      adminApi.listUpcomingCustomerEvents(UPCOMING_DAYS),
      adminApi.getAnniversaries(UPCOMING_DAYS),
    ]);
    setUpcoming(events);
    setSuggestions(anniversaries);
  }, []);

  const loadAll = useCallback(async () => {
    const page = await adminApi.listCustomerEvents({
      q: query.trim() || undefined,
      type: typeFilter || undefined,
      month: monthFilter || undefined,
      limit: LIST_LIMIT,
    });
    setAllEvents(page.items);
    setAllTotal(page.total);
  }, [query, typeFilter, monthFilter]);

  const reload = useCallback(async () => {
    setLoading(true);
    try {
      await (view === "upcoming" ? loadUpcoming() : loadAll());
    } catch {
      // 401 is handled globally
    } finally {
      setLoading(false);
    }
  }, [view, loadUpcoming, loadAll]);

  useEffect(() => {
    void reload();
  }, [reload]);

  const replaceEvent = (updated: CustomerEventOut) => {
    const swap = (list: CustomerEventOut[]) =>
      list.map((e) => (e.id === updated.id ? updated : e));
    setUpcoming(swap);
    setAllEvents(swap);
  };

  const handleAction = async (event: CustomerEventOut, action: CustomerEventStatus) => {
    const result = await run(
      "Зберігаємо позначку…",
      () => adminApi.recordCustomerEventAction(event.id, action),
      { success: `«${event.title}»: ${STATUS_LABELS[action]}` }
    );
    if (result.ok) replaceEvent(result.value);
  };

  const handleDelete = async (event: CustomerEventOut) => {
    const result = await run(
      "Видаляємо свято…",
      () => adminApi.deleteCustomerEvent(event.id),
      { success: "Свято видалено" }
    );
    if (!result.ok) return;
    setUpcoming((list) => list.filter((e) => e.id !== event.id));
    setAllEvents((list) => list.filter((e) => e.id !== event.id));
  };

  const handleSaved = () => {
    setModal(null);
    void reload();
  };

  const visibleSuggestions = filterSuggestions(suggestions, upcoming);

  return (
    <div className="space-y-3">
      <div className="flex gap-2">
        {(
          [
            ["upcoming", `Найближчі ${UPCOMING_DAYS} днів`],
            ["all", "Усі"],
          ] as const
        ).map(([key, label]) => (
          <button
            key={key}
            type="button"
            onClick={() => setView(key)}
            className={`${CHIP} flex-1 ${
              view === key ? "bg-ink text-white" : "border border-line bg-white text-ink"
            }`}
          >
            {label}
          </button>
        ))}
        <button
          type="button"
          onClick={() => setModal({ kind: "create", draft: emptyDraft(kyivToday()) })}
          aria-label="Додати свято"
          className={`${CHIP} inline-flex items-center gap-1 bg-rose-deep text-white`}
        >
          <CalendarPlus className="h-4 w-4" /> Додати
        </button>
      </div>

      {view === "all" && (
        <div className="space-y-2">
          <label className="relative block">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted" />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Імʼя, телефон або назва"
              className="w-full rounded-full border border-line bg-white py-2.5 pl-9 pr-3 text-sm text-ink outline-none focus:border-rose-deep"
            />
          </label>
          <div className="flex gap-1.5 overflow-x-auto pb-1">
            {(["", ...EVENT_TYPES] as const).map((type) => (
              <button
                key={type || "all"}
                type="button"
                onClick={() => setTypeFilter(type)}
                className={`${CHIP} ${
                  typeFilter === type
                    ? "bg-ink text-white"
                    : "border border-line bg-white text-ink"
                }`}
              >
                {type ? eventTypeLabel(type) : "Усі"}
              </button>
            ))}
          </div>
          <select
            value={monthFilter}
            onChange={(e) => setMonthFilter(e.target.value ? Number(e.target.value) : "")}
            className="w-full rounded-full border border-line bg-white px-3 py-2.5 text-sm text-ink"
          >
            <option value="">Будь-який місяць</option>
            {MONTHS.map((name, index) => (
              <option key={name} value={index + 1}>
                {name}
              </option>
            ))}
          </select>
        </div>
      )}

      {loading ? (
        <div className="flex justify-center py-10">
          <Loader2 className="h-6 w-6 animate-spin text-rose-deep" />
        </div>
      ) : view === "upcoming" ? (
        <>
          {upcoming.length === 0 ? (
            <div className="rounded-3xl border border-line bg-white p-6 text-center text-xs text-muted">
              На найближчі {UPCOMING_DAYS} днів свят у календарі немає.
            </div>
          ) : (
            groupUpcomingEvents(upcoming).map((group) => (
              <section key={group.title} className="space-y-2">
                <h3 className="px-1 font-display text-sm font-bold text-ink">
                  {group.title}
                </h3>
                {group.events.map((event) => (
                  <EventCard
                    key={event.id}
                    event={event}
                    onAction={handleAction}
                    onEdit={(e) => setModal({ kind: "edit", event: e })}
                    onDelete={handleDelete}
                  />
                ))}
              </section>
            ))
          )}

          {visibleSuggestions.length > 0 && (
            <section className="space-y-2 pt-2">
              <h3 className="px-1 font-display text-sm font-bold text-ink">
                Підказки з минулих замовлень
              </h3>
              <p className="px-1 text-xs text-muted">
                Рік тому ці клієнти замовляли кульки. Якщо це було свято — додайте
                його в календар.
              </p>
              {visibleSuggestions.map((s) => (
                <article
                  key={`${s.order_number}-${s.anniversary_date}`}
                  className="rounded-3xl border border-dashed border-line bg-white p-4"
                >
                  <div className="flex items-start justify-between gap-2">
                    <div className="min-w-0">
                      <span className="text-[11px] font-bold text-rose-deep">
                        {formatDaysUntil(s.days_until)} · {s.anniversary_date}
                      </span>
                      <h4 className="mt-1 break-words text-sm font-bold text-ink">
                        {s.customer_name} · {s.customer_phone}
                      </h4>
                      <p className="mt-0.5 break-words text-xs text-muted">
                        №{s.order_number} ({s.original_date}): {s.items_summary}
                      </p>
                    </div>
                    <span className="shrink-0 text-sm font-bold text-ink">
                      {formatMoneyUah(s.total_kopecks)}
                    </span>
                  </div>
                  <button
                    type="button"
                    onClick={() =>
                      setModal({ kind: "create", draft: draftFromSuggestion(s) })
                    }
                    className={`${CHIP} mt-3 inline-flex w-full items-center justify-center gap-1 bg-accent-soft text-rose-deep`}
                  >
                    <CalendarPlus className="h-4 w-4" /> Додати в календар
                  </button>
                </article>
              ))}
            </section>
          )}
        </>
      ) : allEvents.length === 0 ? (
        <div className="rounded-3xl border border-line bg-white p-6 text-center text-xs text-muted">
          Свят не знайдено.
        </div>
      ) : (
        <div className="space-y-2">
          <p className="px-1 text-xs text-muted">
            Знайдено: {allTotal}
            {allTotal > allEvents.length && ` (показано ${allEvents.length})`}
          </p>
          {allEvents.map((event) => (
            <EventCard
              key={event.id}
              event={event}
              onAction={handleAction}
              onEdit={(e) => setModal({ kind: "edit", event: e })}
              onDelete={handleDelete}
            />
          ))}
        </div>
      )}

      {modal && (
        <CustomerEventModal
          mode={modal}
          onClose={() => setModal(null)}
          onSaved={handleSaved}
        />
      )}
    </div>
  );
}
