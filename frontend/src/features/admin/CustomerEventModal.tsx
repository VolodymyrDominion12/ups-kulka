"use client";

import React, { useState } from "react";
import { Loader2, X } from "lucide-react";

import {
  adminApi,
  type CreateCustomerEventInput,
  type CustomerEventOut,
  type CustomerEventType,
  formatMoneyUah,
  type ReminderDays,
} from "@/shared/api/admin";
import {
  EVENT_TYPES,
  eventTypeLabel,
  needsConsent,
  REMINDER_OPTIONS,
} from "@/shared/lib/customerEvents";
import { useAdminFeedback } from "@/shared/ui/AdminFeedback";

export type CustomerEventModalMode =
  | { kind: "create"; draft: CreateCustomerEventInput }
  | { kind: "edit"; event: CustomerEventOut };

interface CustomerEventModalProps {
  mode: CustomerEventModalMode;
  onClose: () => void;
  onSaved: (event: CustomerEventOut) => void;
}

function initialForm(mode: CustomerEventModalMode): CreateCustomerEventInput {
  if (mode.kind === "create") return mode.draft;
  const e = mode.event;
  return {
    customer_name: e.customer_name,
    customer_phone: e.customer_phone,
    event_type: e.event_type,
    title: e.title,
    event_date: e.event_date,
    repeats_yearly: e.repeats_yearly,
    reminder_days: e.reminder_days as ReminderDays,
    note: e.note,
    consent_confirmed: e.consent_confirmed_at !== null,
    source_order_number: e.source_order_number,
    source_order_total_kopecks: e.source_order_total_kopecks,
    source_items_summary: e.source_items_summary,
  };
}

const INPUT =
  "mt-1 w-full rounded-2xl border border-line bg-surface px-3 py-2.5 text-sm text-ink outline-none focus:border-rose-deep";
const LABEL = "text-xs font-bold text-muted";

export function CustomerEventModal({ mode, onClose, onSaved }: CustomerEventModalProps) {
  const { run, busy } = useAdminFeedback();
  const [form, setForm] = useState<CreateCustomerEventInput>(() => initialForm(mode));
  const [error, setError] = useState<string | null>(null);
  const isEdit = mode.kind === "edit";
  const hadConsent = isEdit && mode.event.consent_confirmed_at !== null;

  const set = <K extends keyof CreateCustomerEventInput>(
    key: K,
    value: CreateCustomerEventInput[K]
  ) => setForm((prev) => ({ ...prev, [key]: value }));

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (busy) return;
    setError(null);
    const result = await run(
      "Зберігаємо свято…",
      () =>
        mode.kind === "edit"
          ? adminApi.updateCustomerEvent(mode.event.id, {
              customer_name: form.customer_name,
              customer_phone: form.customer_phone,
              event_type: form.event_type,
              title: form.title,
              event_date: form.event_date,
              repeats_yearly: form.repeats_yearly,
              reminder_days: form.reminder_days,
              note: form.note,
              consent_confirmed: form.consent_confirmed,
            })
          : adminApi.createCustomerEvent(form),
      {
        success: isEdit ? "Свято оновлено" : "Свято додано в календар",
        errorFallback: "Не вдалося зберегти свято",
      }
    );
    if (!result.ok) {
      setError(result.error);
      return;
    }
    onSaved(result.value);
  };

  const showConsent = needsConsent(form.event_type);
  const hasSource = Boolean(form.source_order_number);

  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-black/50 p-0 sm:items-center sm:p-4">
      <div className="max-h-[90vh] w-full max-w-lg overflow-y-auto rounded-t-3xl bg-white p-5 shadow-xl sm:rounded-3xl">
        <div className="flex items-center justify-between gap-2">
          <h3 className="font-display text-lg font-bold text-ink">
            {isEdit ? "Редагувати свято" : "🎂 Додати свято"}
          </h3>
          <button
            type="button"
            onClick={onClose}
            aria-label="Закрити"
            className="flex h-10 w-10 items-center justify-center rounded-full text-muted hover:bg-surface"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {hasSource && (
          <p className="mt-2 rounded-2xl bg-surface px-3 py-2 text-xs text-muted">
            Замовлення №{form.source_order_number}
            {form.source_order_total_kopecks != null &&
              ` · ${formatMoneyUah(form.source_order_total_kopecks)}`}
            {form.source_items_summary && (
              <>
                <br />
                <span className="text-ink">{form.source_items_summary}</span>
              </>
            )}
          </p>
        )}

        <form onSubmit={handleSubmit} className="mt-4 space-y-3">
          <div>
            <span className={LABEL}>Тип</span>
            <div className="mt-1 grid grid-cols-2 gap-1.5">
              {EVENT_TYPES.map((type: CustomerEventType) => (
                <button
                  key={type}
                  type="button"
                  onClick={() => set("event_type", type)}
                  className={`min-h-[40px] rounded-full px-3 text-xs font-bold ${
                    form.event_type === type
                      ? "bg-ink text-white"
                      : "border border-line bg-surface text-ink"
                  }`}
                >
                  {eventTypeLabel(type)}
                </button>
              ))}
            </div>
          </div>

          <label className="block">
            <span className={LABEL}>Назва</span>
            <input
              required
              maxLength={160}
              value={form.title}
              onChange={(e) => set("title", e.target.value)}
              placeholder="День народження Софійки"
              className={INPUT}
            />
          </label>

          <div className="grid grid-cols-2 gap-2">
            <label className="block">
              <span className={LABEL}>Дата</span>
              <input
                required
                type="date"
                value={form.event_date}
                onChange={(e) => set("event_date", e.target.value)}
                className={INPUT}
              />
            </label>
            <label className="block">
              <span className={LABEL}>Нагадати за</span>
              <select
                value={form.reminder_days}
                onChange={(e) =>
                  set("reminder_days", Number(e.target.value) as ReminderDays)
                }
                className={INPUT}
              >
                {REMINDER_OPTIONS.map((days) => (
                  <option key={days} value={days}>
                    {days} дн.
                  </option>
                ))}
              </select>
            </label>
          </div>

          <label className="flex min-h-[40px] items-center gap-2 text-sm text-ink">
            <input
              type="checkbox"
              checked={form.repeats_yearly ?? true}
              onChange={(e) => set("repeats_yearly", e.target.checked)}
              className="h-5 w-5"
            />
            Повторювати щороку
          </label>

          <div className="grid grid-cols-2 gap-2">
            <label className="block">
              <span className={LABEL}>Імʼя клієнта</span>
              <input
                required
                maxLength={120}
                value={form.customer_name}
                onChange={(e) => set("customer_name", e.target.value)}
                className={INPUT}
              />
            </label>
            <label className="block">
              <span className={LABEL}>Телефон</span>
              <input
                required
                type="tel"
                value={form.customer_phone}
                onChange={(e) => set("customer_phone", e.target.value)}
                placeholder="093 123 45 67"
                className={INPUT}
              />
            </label>
          </div>

          <label className="block">
            <span className={LABEL}>Нотатка</span>
            <textarea
              maxLength={1000}
              rows={2}
              value={form.note}
              onChange={(e) => set("note", e.target.value)}
              placeholder="5 років, любить рожеві кульки"
              className={INPUT}
            />
          </label>

          {showConsent && (
            <label className="flex items-start gap-2 rounded-2xl border border-amber-200 bg-amber-50 px-3 py-2.5 text-xs text-amber-950">
              <input
                type="checkbox"
                checked={form.consent_confirmed ?? false}
                disabled={hadConsent}
                onChange={(e) => set("consent_confirmed", e.target.checked)}
                className="mt-0.5 h-5 w-5 shrink-0"
              />
              Клієнт погодився, що ми збережемо імʼя та дату народження дитини,
              щоб нагадати про свято.
            </label>
          )}

          {error && (
            <p className="rounded-2xl bg-rose-50 px-3 py-2 text-xs font-semibold text-rose-800">
              {error}
            </p>
          )}

          <button
            type="submit"
            disabled={busy || (showConsent && !form.consent_confirmed)}
            className="flex min-h-[44px] w-full items-center justify-center gap-2 rounded-full bg-rose-deep px-4 text-sm font-bold text-white disabled:opacity-50"
          >
            {busy && <Loader2 className="h-4 w-4 animate-spin" />}
            {busy ? "Зберігаємо…" : "Зберегти"}
          </button>
        </form>
      </div>
    </div>
  );
}
