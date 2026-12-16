"use client";

import React, { useState } from "react";
import {
  Check,
  Copy,
  ExternalLink,
  Loader2,
  RefreshCw,
  Settings2,
  Share2,
  X,
} from "lucide-react";

import {
  adminApi,
  IntegrationOut,
  PublicationSourceType,
  SocialPublicationOut,
} from "@/shared/api/admin";
import {
  buildSocialCaptionPreview,
  defaultSelectedIntegrationIds,
  getProviderMeta,
  publicationStatusLabel,
  summarizePublishBatch,
} from "@/shared/lib/integrations";
import { useAdminFeedback } from "@/shared/ui/AdminFeedback";

interface SocialChannelSelectorProps {
  integrations: IntegrationOut[];
  selectedIds: string[];
  onChangeSelected: (ids: string[]) => void;
  captionOverride: string;
  onChangeCaption: (value: string) => void;
  previewContext: {
    isProduct: boolean;
    name: string;
    description?: string;
    priceUah?: number | null;
    url?: string;
  };
  onOpenIntegrations?: () => void;
}

export function SocialChannelSelector({
  integrations,
  selectedIds,
  onChangeSelected,
  captionOverride,
  onChangeCaption,
  previewContext,
  onOpenIntegrations,
}: SocialChannelSelectorProps) {
  const [copied, setCopied] = useState(false);
  const { notify } = useAdminFeedback();

  const enabled = integrations.filter((item) => item.is_enabled);
  const toggleChannel = (id: string) => {
    if (selectedIds.includes(id)) {
      onChangeSelected(selectedIds.filter((x) => x !== id));
    } else {
      onChangeSelected([...selectedIds, id]);
    }
  };

  const fallbackText =
    captionOverride.trim() || buildSocialCaptionPreview(previewContext);

  const handleCopyCaption = async () => {
    try {
      await navigator.clipboard.writeText(fallbackText);
      setCopied(true);
      notify("Текст поста скопійовано", "success");
      setTimeout(() => setCopied(false), 2000);
    } catch {
      notify("Не вдалося скопіювати текст", "error");
    }
  };

  return (
    <section className="rounded-3xl border border-line bg-white p-4 shadow-sm">
      <div className="flex items-start justify-between gap-2">
        <div>
          <span className="text-xs font-bold uppercase tracking-wider text-rose-deep">
            Соцмережі та інтеграції
          </span>
          <h2 className="font-display text-base font-bold text-ink">
            Опублікувати одночасно ({selectedIds.length})
          </h2>
        </div>
        {onOpenIntegrations && (
          <button
            type="button"
            onClick={onOpenIntegrations}
            className="inline-flex min-h-[36px] items-center gap-1 rounded-full border border-line bg-surface px-3 text-xs font-semibold text-ink hover:border-rose"
          >
            <Settings2 className="h-3.5 w-3.5" /> Налаштувати
          </button>
        )}
      </div>

      {enabled.length === 0 ? (
        <div className="mt-3 rounded-2xl border border-dashed border-line bg-surface p-3 text-xs text-muted">
          <p>
            Поки немає активних інтеграцій (Instagram, Facebook, TikTok, Telegram, Webhook).
          </p>
          {onOpenIntegrations && (
            <button
              type="button"
              onClick={onOpenIntegrations}
              className="mt-2 inline-flex min-h-[40px] items-center gap-1.5 rounded-full bg-ink px-4 text-xs font-bold text-white"
            >
              <Settings2 className="h-3.5 w-3.5" /> Додати інтеграцію
            </button>
          )}
        </div>
      ) : (
        <div className="mt-3 flex flex-wrap gap-2">
          {enabled.map((item) => {
            const active = selectedIds.includes(item.id);
            const meta = getProviderMeta(item.provider);
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => toggleChannel(item.id)}
                className={`inline-flex min-h-[42px] items-center gap-1.5 rounded-full px-3.5 py-2 text-xs font-bold transition active:scale-95 ${
                  active
                    ? "bg-rose-deep text-white shadow-sm"
                    : "border border-line bg-surface text-ink"
                }`}
              >
                <span>{active ? "✓" : "+"}</span>
                <span>{item.name}</span>
                <span
                  className={`rounded-full px-1.5 py-0.5 text-[10px] ${
                    active ? "bg-white/20 text-white" : "bg-white text-muted"
                  }`}
                >
                  {meta.shortLabel}
                  {item.dry_run ? " · тест" : ""}
                </span>
              </button>
            );
          })}
        </div>
      )}

      <div className="mt-3">
        <div className="flex items-center justify-between gap-2">
          <label className="text-xs font-semibold text-muted">
            Текст для соцмереж (залиште порожнім для шаблону каналу)
          </label>
          <button
            type="button"
            onClick={handleCopyCaption}
            className="inline-flex min-h-[34px] items-center gap-1 rounded-full border border-line bg-surface px-3 text-[11px] font-bold text-ink hover:border-rose"
          >
            {copied ? (
              <>
                <Check className="h-3.5 w-3.5 text-emerald-600" /> Скопійовано
              </>
            ) : (
              <>
                <Copy className="h-3.5 w-3.5" /> Скопіювати текст
              </>
            )}
          </button>
        </div>
        <textarea
          rows={3}
          placeholder={buildSocialCaptionPreview(previewContext)}
          value={captionOverride}
          onChange={(e) => onChangeCaption(e.target.value)}
          className="mt-1.5 w-full rounded-2xl border border-line bg-surface p-3 text-xs text-ink focus:border-rose focus:outline-none"
        />
      </div>
    </section>
  );
}

interface SocialPublishResultsListProps {
  results: SocialPublicationOut[];
  onRetried?: (updated: SocialPublicationOut) => void;
}

export function SocialPublishResultsList({
  results,
  onRetried,
}: SocialPublishResultsListProps) {
  const [retryingId, setRetryingId] = useState<string | null>(null);
  const { notify } = useAdminFeedback();

  if (results.length === 0) return null;

  const handleRetry = async (pub: SocialPublicationOut) => {
    if (retryingId) return;
    setRetryingId(pub.id);
    try {
      const updated = await adminApi.retrySocialPublication(pub.id);
      onRetried?.(updated);
      notify(
        updated.status === "failed"
          ? `Повтор не вдався: ${updated.error_message || "помилка"}`
          : `Опубліковано в ${updated.integration_name}`,
        updated.status === "failed" ? "error" : "success",
      );
    } catch (err) {
      notify(err instanceof Error ? err.message : "Помилка повторної спроби", "error");
    } finally {
      setRetryingId(null);
    }
  };

  return (
    <ul className="mt-2.5 space-y-2">
      {results.map((pub) => {
        const meta = getProviderMeta(pub.provider);
        const statusStyle =
          pub.status === "published"
            ? "bg-emerald-100 text-emerald-800"
            : pub.status === "dry_run"
              ? "bg-amber-100 text-amber-800"
              : "bg-red-100 text-red-700";
        return (
          <li
            key={pub.id}
            className="rounded-2xl border border-line bg-white p-2.5 text-xs"
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-1.5">
                <span className={`rounded-full border px-2 py-0.5 text-[10px] font-bold ${meta.badgeClass}`}>
                  {meta.shortLabel}
                </span>
                <span className="font-bold text-ink">{pub.integration_name}</span>
              </div>
              <span className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${statusStyle}`}>
                {publicationStatusLabel(pub.status)}
              </span>
            </div>
            {pub.error_message && (
              <p className="mt-1.5 text-[11px] font-medium text-red-700">{pub.error_message}</p>
            )}
            <div className="mt-2 flex flex-wrap items-center gap-2">
              {pub.external_url && (
                <a
                  href={pub.external_url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex min-h-[34px] items-center gap-1 rounded-full bg-surface px-3 text-[11px] font-bold text-ink hover:text-rose-deep"
                >
                  <ExternalLink className="h-3 w-3" /> Відкрити пост
                </a>
              )}
              {pub.status === "failed" && pub.integration_id && (
                <button
                  type="button"
                  disabled={retryingId === pub.id}
                  onClick={() => handleRetry(pub)}
                  className="inline-flex min-h-[34px] items-center gap-1 rounded-full bg-ink px-3 text-[11px] font-bold text-white disabled:opacity-50"
                >
                  {retryingId === pub.id ? (
                    <Loader2 className="h-3 w-3 animate-spin" />
                  ) : (
                    <RefreshCw className="h-3 w-3" />
                  )}
                  Повторити
                </button>
              )}
            </div>
          </li>
        );
      })}
    </ul>
  );
}

interface SocialShareModalProps {
  sourceType: PublicationSourceType;
  sourceId: string;
  title: string;
  description?: string;
  priceUah?: number | null;
  publicUrl?: string;
  integrations: IntegrationOut[];
  onClose: () => void;
  onOpenIntegrations?: () => void;
}

export function SocialShareModal({
  sourceType,
  sourceId,
  title,
  description = "",
  priceUah = null,
  publicUrl = "",
  integrations,
  onClose,
  onOpenIntegrations,
}: SocialShareModalProps) {
  const [selectedIds, setSelectedIds] = useState<string[]>(() =>
    defaultSelectedIntegrationIds(integrations),
  );
  const [captionOverride, setCaptionOverride] = useState("");
  const [results, setResults] = useState<SocialPublicationOut[]>([]);
  const [submitting, setSubmitting] = useState(false);
  const { run, notify } = useAdminFeedback();

  const handlePublish = async () => {
    if (selectedIds.length === 0) {
      notify("Оберіть хоча б одну активну інтеграцію", "error");
      return;
    }
    setSubmitting(true);
    const res = await run(
      "Публікуємо в соцмережі…",
      () =>
        adminApi.publishToSocials({
          source_type: sourceType,
          source_id: sourceId,
          integration_ids: selectedIds,
          caption_override: captionOverride.trim() || null,
        }),
      { errorFallback: "Не вдалося виконати публікацію в соцмережі" },
    );
    setSubmitting(false);
    if (res.ok) {
      setResults(res.value.results);
      const summary = summarizePublishBatch(res.value.results);
      notify(summary.message, summary.tone);
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Публікація в соцмережі"
      className="fixed inset-0 z-50 flex items-end justify-center bg-ink/60 p-3 backdrop-blur-sm sm:items-center"
      onClick={onClose}
    >
      <div
        className="max-h-[90vh] w-full max-w-lg overflow-y-auto rounded-3xl bg-bg p-4 shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="mb-3 flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Share2 className="h-4 w-4 text-rose-deep" />
            <h3 className="font-display text-base font-bold text-ink">
              Поділитись: {title}
            </h3>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Закрити"
            className="inline-flex h-10 w-10 items-center justify-center rounded-full border border-line bg-white text-muted"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <SocialChannelSelector
          integrations={integrations}
          selectedIds={selectedIds}
          onChangeSelected={setSelectedIds}
          captionOverride={captionOverride}
          onChangeCaption={setCaptionOverride}
          previewContext={{
            isProduct: sourceType === "product",
            name: title,
            description,
            priceUah,
            url: publicUrl,
          }}
          onOpenIntegrations={
            onOpenIntegrations
              ? () => {
                  onClose();
                  onOpenIntegrations();
                }
              : undefined
          }
        />

        <div className="mt-3 flex gap-2">
          <button
            type="button"
            onClick={onClose}
            className="min-h-[46px] rounded-full border border-line bg-white px-4 text-xs font-bold text-muted"
          >
            Закрити
          </button>
          <button
            type="button"
            disabled={submitting || selectedIds.length === 0}
            onClick={handlePublish}
            className="flex min-h-[46px] flex-1 items-center justify-center gap-2 rounded-full bg-ink px-5 text-xs font-bold text-white disabled:opacity-50"
          >
            {submitting ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" /> Публікуємо…
              </>
            ) : (
              <>
                <Share2 className="h-4 w-4" /> Опублікувати в обрані ({selectedIds.length})
              </>
            )}
          </button>
        </div>

        <SocialPublishResultsList
          results={results}
          onRetried={(updated) =>
            setResults((prev) => prev.map((r) => (r.id === updated.id ? updated : r)))
          }
        />
      </div>
    </div>
  );
}
