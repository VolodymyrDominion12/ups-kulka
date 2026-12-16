"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import {
  ArrowLeft,
  ArrowRight,
  Camera,
  Eye,
  EyeOff,
  ImagePlus,
  Link2,
  Loader2,
  Pencil,
  Plus,
  Search,
  Share2,
  Trash2,
  X,
} from "lucide-react";

import {
  adminApi,
  formatMoneyUah,
  IntegrationOut,
  MediaAssetOut,
  ProductOut,
  SocialPublicationOut,
  WorkOut,
} from "@/shared/api/admin";
import {
  defaultSelectedIntegrationIds,
  summarizePublishBatch,
} from "@/shared/lib/integrations";
import {
  filterAdminWorks,
  toggleLinkedProduct,
  validateWorkForm,
  WorkVisibilityFilter,
} from "@/shared/lib/works";
import { useAdminFeedback } from "@/shared/ui/AdminFeedback";
import {
  SocialChannelSelector,
  SocialPublishResultsList,
  SocialShareModal,
} from "@/features/admin/SocialPublishPanel";

interface WorksTabProps {
  products: ProductOut[];
  integrations: IntegrationOut[];
  onOpenIntegrations: () => void;
}

interface EditablePhoto {
  media_id: string;
  previewUrl: string;
}

export function WorksTab({
  products,
  integrations,
  onOpenIntegrations,
}: WorksTabProps) {
  const cameraRef = useRef<HTMLInputElement | null>(null);
  const galleryRef = useRef<HTMLInputElement | null>(null);

  const [works, setWorks] = useState<WorkOut[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [visibility, setVisibility] = useState<WorkVisibilityFilter>("all");

  // Form state (create or edit)
  const [showForm, setShowForm] = useState(false);
  const [editingWork, setEditingWork] = useState<WorkOut | null>(null);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [isActive, setIsActive] = useState(true);
  const [photos, setPhotos] = useState<EditablePhoto[]>([]);
  const [uploadingCount, setUploadingCount] = useState(0);
  const [linkedProductIds, setLinkedProductIds] = useState<string[]>([]);
  const [productQuery, setProductQuery] = useState("");
  const [selectedSocialIds, setSelectedSocialIds] = useState<string[]>(() =>
    defaultSelectedIntegrationIds(integrations),
  );
  const [captionOverride, setCaptionOverride] = useState("");
  const [lastSocialResults, setLastSocialResults] = useState<SocialPublicationOut[]>([]);
  const [formError, setFormError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [shareTarget, setShareTarget] = useState<WorkOut | null>(null);

  const { run, notify } = useAdminFeedback();

  const loadWorks = useCallback(async () => {
    setLoading(true);
    try {
      const page = await adminApi.listAdminWorks({ limit: 100 });
      setWorks(page.items);
    } catch (err) {
      notify(
        err instanceof Error ? err.message : "Не вдалося завантажити роботи",
        "error",
      );
    } finally {
      setLoading(false);
    }
  }, [notify]);

  useEffect(() => {
    void loadWorks();
  }, [loadWorks]);

  const openCreateForm = () => {
    setEditingWork(null);
    setTitle("");
    setDescription("");
    setIsActive(true);
    setPhotos([]);
    setLinkedProductIds([]);
    setProductQuery("");
    setSelectedSocialIds(defaultSelectedIntegrationIds(integrations));
    setCaptionOverride("");
    setLastSocialResults([]);
    setFormError(null);
    setShowForm(true);
  };

  const openEditForm = (work: WorkOut) => {
    setEditingWork(work);
    setTitle(work.title);
    setDescription(work.description);
    setIsActive(work.is_active);
    setPhotos(
      work.images.map((img) => ({
        media_id: img.media_id,
        previewUrl: img.variants["320w"] || `${img.url_prefix}/320w.webp`,
      })),
    );
    setLinkedProductIds(work.products.map((p) => p.id));
    setProductQuery("");
    setSelectedSocialIds([]);
    setCaptionOverride("");
    setLastSocialResults([]);
    setFormError(null);
    setShowForm(true);
  };

  const handleFilesSelected = async (files: FileList | null) => {
    if (!files || files.length === 0 || uploadingCount > 0) return;
    setFormError(null);
    const remaining = Math.max(0, 10 - photos.length);
    const batch = Array.from(files).slice(0, remaining);
    if (batch.length === 0) {
      notify("Максимум 10 фото на одну роботу", "error");
      return;
    }
    setUploadingCount(batch.length);
    let added = 0;
    for (const file of batch) {
      try {
        const asset: MediaAssetOut = await adminApi.uploadMedia(file);
        setPhotos((prev) => [
          ...prev,
          {
            media_id: asset.id,
            previewUrl: asset.variants["320w"] || `${asset.url_prefix}/320w.webp`,
          },
        ]);
        added += 1;
      } catch (err) {
        notify(
          err instanceof Error ? err.message : "Не вдалося завантажити фото",
          "error",
        );
      } finally {
        setUploadingCount((c) => Math.max(0, c - 1));
      }
    }
    if (added > 0) {
      notify(added === 1 ? "Фото додано" : `Додано фото: ${added}`, "success");
    }
  };

  const movePhoto = (index: number, direction: -1 | 1) => {
    const target = index + direction;
    if (target < 0 || target >= photos.length) return;
    setPhotos((prev) => {
      const copy = [...prev];
      const [item] = copy.splice(index, 1);
      copy.splice(target, 0, item);
      return copy;
    });
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (saving || uploadingCount > 0) return;
    const validationErr = validateWorkForm({
      title,
      description,
      mediaIds: photos.map((p) => p.media_id),
      productIds: linkedProductIds,
    });
    if (validationErr) {
      setFormError(validationErr);
      notify(validationErr, "error");
      return;
    }

    setFormError(null);
    setSaving(true);
    const payload = {
      title: title.trim(),
      description: description.trim(),
      is_active: isActive,
      media_ids: photos.map((p) => p.media_id),
      product_ids: linkedProductIds,
    };

    const res = await run(
      editingWork ? "Зберігаємо роботу…" : "Публікуємо роботу…",
      () =>
        editingWork
          ? adminApi.updateWork(editingWork.id, payload)
          : adminApi.createWork(payload),
      {
        success: editingWork ? "Роботу оновлено" : "Роботу додано в «Наші роботи»",
        errorFallback: "Не вдалося зберегти роботу",
      },
    );

    if (!res.ok) {
      setSaving(false);
      setFormError(res.error);
      return;
    }

    const savedWork = res.value;
    setWorks((prev) =>
      editingWork
        ? prev.map((w) => (w.id === savedWork.id ? savedWork : w))
        : [savedWork, ...prev],
    );

    if (selectedSocialIds.length > 0) {
      const socialRes = await run(
        "Публікуємо роботу в соцмережі…",
        () =>
          adminApi.publishToSocials({
            source_type: "work",
            source_id: savedWork.id,
            integration_ids: selectedSocialIds,
            caption_override: captionOverride.trim() || null,
          }),
        { errorFallback: "Роботу збережено, але виникла помилка соцмереж" },
      );
      if (socialRes.ok) {
        setLastSocialResults(socialRes.value.results);
        const summary = summarizePublishBatch(socialRes.value.results);
        notify(summary.message, summary.tone);
      }
      setSaving(false);
      setEditingWork(savedWork);
      return;
    }

    setSaving(false);
    setShowForm(false);
  };

  const handleToggleActive = async (work: WorkOut) => {
    const res = await run(
      work.is_active ? "Ховаємо роботу…" : "Публікуємо роботу…",
      () => adminApi.updateWork(work.id, { is_active: !work.is_active }),
      {
        success: work.is_active ? "Роботу приховано з сайту" : "Роботу показано на сайті",
        errorFallback: "Не вдалося змінити видимість",
      },
    );
    if (res.ok) {
      setWorks((prev) => prev.map((w) => (w.id === work.id ? res.value : w)));
    }
  };

  const handleDelete = async (work: WorkOut) => {
    if (!window.confirm(`Видалити роботу «${work.title}»?`)) return;
    const res = await run(
      "Видаляємо роботу…",
      () => adminApi.deleteWork(work.id),
      {
        success: "Роботу видалено",
        errorFallback: "Не вдалося видалити роботу",
      },
    );
    if (res.ok) {
      setWorks((prev) => prev.filter((w) => w.id !== work.id));
    }
  };

  const filteredProducts = products.filter((p) => {
    const q = productQuery.trim().toLowerCase();
    if (!q) return true;
    return p.name.toLowerCase().includes(q) || p.slug.toLowerCase().includes(q);
  });

  const filteredWorks = filterAdminWorks(works, { q: search, visibility });

  return (
    <div className="space-y-4 pb-28">
      {/* Header action */}
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="font-display text-lg font-extrabold text-ink">
            Наші роботи ({works.length})
          </h2>
          <p className="text-xs text-muted">
            Прив&apos;язуйте живі фото до товарів — вони з&apos;являться на сторінці товару й у /nashi-roboty
          </p>
        </div>
        <button
          type="button"
          onClick={showForm ? () => setShowForm(false) : openCreateForm}
          className="inline-flex min-h-[44px] items-center gap-1.5 rounded-full bg-rose-deep px-4 text-xs font-bold text-white shadow-sm active:scale-95"
        >
          {showForm ? (
            <>
              <X className="h-4 w-4" /> Закрити форму
            </>
          ) : (
            <>
              <Plus className="h-4 w-4" /> Додати роботу
            </>
          )}
        </button>
      </div>

      {/* Create / Edit Work Form */}
      {showForm && (
        <form onSubmit={handleSave} className="space-y-4">
          <section className="rounded-3xl border border-line bg-white p-4 shadow-sm">
            <h3 className="font-display text-base font-bold text-ink">
              {editingWork ? "Редагувати роботу" : "Нова робота"}
            </h3>

            {/* Photo upload */}
            <div className="mt-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-muted">
                  Фото роботи ({photos.length}/10)
                </span>
                {uploadingCount > 0 && (
                  <span className="inline-flex items-center gap-1 text-xs font-bold text-rose-deep">
                    <Loader2 className="h-3.5 w-3.5 animate-spin" /> Завантажуємо…
                  </span>
                )}
              </div>

              <input
                ref={cameraRef}
                type="file"
                accept="image/*"
                capture="environment"
                className="hidden"
                onChange={(e) => {
                  void handleFilesSelected(e.target.files);
                  e.target.value = "";
                }}
              />
              <input
                ref={galleryRef}
                type="file"
                accept="image/*"
                multiple
                className="hidden"
                onChange={(e) => {
                  void handleFilesSelected(e.target.files);
                  e.target.value = "";
                }}
              />

              <div className="mt-2 grid grid-cols-2 gap-2">
                <button
                  type="button"
                  disabled={uploadingCount > 0}
                  onClick={() => cameraRef.current?.click()}
                  className="inline-flex min-h-[46px] items-center justify-center gap-1.5 rounded-2xl bg-ink px-3 text-xs font-bold text-white disabled:opacity-50"
                >
                  <Camera className="h-4 w-4" /> Зняти на камеру
                </button>
                <button
                  type="button"
                  disabled={uploadingCount > 0}
                  onClick={() => galleryRef.current?.click()}
                  className="inline-flex min-h-[46px] items-center justify-center gap-1.5 rounded-2xl border border-line bg-surface px-3 text-xs font-bold text-ink disabled:opacity-50"
                >
                  <ImagePlus className="h-4 w-4" /> З галереї
                </button>
              </div>

              {photos.length > 0 && (
                <div className="mt-3 grid grid-cols-3 gap-2">
                  {photos.map((photo, idx) => (
                    <div
                      key={`${photo.media_id}-${idx}`}
                      className="relative overflow-hidden rounded-2xl border border-line bg-surface"
                    >
                      <img
                        src={photo.previewUrl}
                        alt=""
                        className="aspect-[4/5] w-full object-cover"
                      />
                      {idx === 0 && (
                        <span className="absolute left-1.5 top-1.5 rounded-full bg-rose-deep px-2 py-0.5 text-[10px] font-bold text-white">
                          Головне
                        </span>
                      )}
                      <div className="flex items-center justify-between bg-white/95 p-1">
                        <button
                          type="button"
                          aria-label="Ліворуч"
                          disabled={idx === 0}
                          onClick={() => movePhoto(idx, -1)}
                          className="inline-flex h-7 w-7 items-center justify-center rounded-full text-ink disabled:opacity-30"
                        >
                          <ArrowLeft className="h-3.5 w-3.5" />
                        </button>
                        <button
                          type="button"
                          aria-label="Праворуч"
                          disabled={idx === photos.length - 1}
                          onClick={() => movePhoto(idx, 1)}
                          className="inline-flex h-7 w-7 items-center justify-center rounded-full text-ink disabled:opacity-30"
                        >
                          <ArrowRight className="h-3.5 w-3.5" />
                        </button>
                        <button
                          type="button"
                          aria-label="Видалити фото"
                          onClick={() =>
                            setPhotos((prev) => prev.filter((_, i) => i !== idx))
                          }
                          className="inline-flex h-7 w-7 items-center justify-center rounded-full text-red-600"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Title & description */}
            <div className="mt-4 space-y-3">
              <div>
                <label className="block text-xs font-semibold text-muted">
                  Назва роботи *
                </label>
                <input
                  type="text"
                  required
                  maxLength={160}
                  placeholder="Напр.: Фотозона на рочок Софійки в ресторані"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  className="mt-1 min-h-[46px] w-full rounded-2xl border border-line bg-surface px-3.5 text-sm font-medium text-ink focus:border-rose focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-muted">
                  Опис (опційно)
                </label>
                <textarea
                  rows={2}
                  maxLength={2000}
                  placeholder="Коротко про палітру, локацію або склад оформлення..."
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  className="mt-1 w-full rounded-2xl border border-line bg-surface p-3 text-sm text-ink focus:border-rose focus:outline-none"
                />
              </div>

              <label className="flex min-h-[42px] cursor-pointer items-center gap-2.5 rounded-2xl border border-line bg-surface px-3.5 text-xs font-bold text-ink">
                <input
                  type="checkbox"
                  checked={isActive}
                  onChange={(e) => setIsActive(e.target.checked)}
                  className="h-4 w-4 accent-rose-deep"
                />
                Показувати на вітрині (сторінка товару та /nashi-roboty)
              </label>
            </div>
          </section>

          {/* Linked Products Picker */}
          <section className="rounded-3xl border border-line bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between gap-2">
              <div>
                <span className="text-xs font-bold uppercase tracking-wider text-rose-deep">
                  Прив&apos;язка до товарів
                </span>
                <h3 className="font-display text-base font-bold text-ink">
                  На яких товарах показати ({linkedProductIds.length}/20)
                </h3>
              </div>
              <Link2 className="h-4 w-4 text-muted" />
            </div>

            {linkedProductIds.length > 0 && (
              <div className="mt-2.5 flex flex-wrap gap-1.5">
                {linkedProductIds.map((pid) => {
                  const prod = products.find((p) => p.id === pid);
                  if (!prod) return null;
                  return (
                    <button
                      key={pid}
                      type="button"
                      onClick={() =>
                        setLinkedProductIds((prev) => toggleLinkedProduct(prev, pid))
                      }
                      className="inline-flex min-h-[34px] items-center gap-1 rounded-full bg-rose-deep px-3 text-xs font-bold text-white"
                    >
                      <span className="max-w-[180px] truncate">{prod.name}</span>
                      <X className="h-3.5 w-3.5" />
                    </button>
                  );
                })}
              </div>
            )}

            <div className="relative mt-3">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted" />
              <input
                type="text"
                placeholder="Пошук товару для прив'язки..."
                value={productQuery}
                onChange={(e) => setProductQuery(e.target.value)}
                className="min-h-[42px] w-full rounded-2xl border border-line bg-surface pl-9 pr-3 text-xs text-ink focus:border-rose focus:outline-none"
              />
            </div>

            <div className="mt-2.5 max-h-56 space-y-1.5 overflow-y-auto pr-1">
              {filteredProducts.slice(0, 40).map((prod) => {
                const selected = linkedProductIds.includes(prod.id);
                const thumb = prod.images[0]?.variants["320w"];
                return (
                  <button
                    key={prod.id}
                    type="button"
                    onClick={() =>
                      setLinkedProductIds((prev) => toggleLinkedProduct(prev, prod.id))
                    }
                    className={`flex min-h-[46px] w-full items-center gap-2.5 rounded-2xl border px-2.5 py-1.5 text-left transition ${
                      selected
                        ? "border-rose-deep bg-accent-soft/60"
                        : "border-line bg-surface hover:border-rose/50"
                    }`}
                  >
                    {thumb ? (
                      <img
                        src={thumb}
                        alt=""
                        className="h-9 w-9 shrink-0 rounded-xl object-cover"
                      />
                    ) : (
                      <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-white text-sm">
                        🎈
                      </span>
                    )}
                    <div className="min-w-0 flex-1">
                      <div className="truncate text-xs font-bold text-ink">{prod.name}</div>
                      <div className="text-[11px] text-muted">
                        {formatMoneyUah(prod.price_kopecks)}
                        {!prod.is_active && " · прихований"}
                      </div>
                    </div>
                    <span
                      className={`shrink-0 rounded-full px-2.5 py-1 text-[11px] font-bold ${
                        selected ? "bg-rose-deep text-white" : "bg-white text-muted"
                      }`}
                    >
                      {selected ? "✓ Обрано" : "+ Додати"}
                    </span>
                  </button>
                );
              })}
              {filteredProducts.length === 0 && (
                <p className="py-3 text-center text-xs text-muted">Товарів не знайдено</p>
              )}
            </div>
          </section>

          {/* Cross-post to socials */}
          <SocialChannelSelector
            integrations={integrations}
            selectedIds={selectedSocialIds}
            onChangeSelected={setSelectedSocialIds}
            captionOverride={captionOverride}
            onChangeCaption={setCaptionOverride}
            previewContext={{
              isProduct: false,
              name: title || "Наша робота",
              description,
              url: typeof window !== "undefined" ? `${window.location.origin}/nashi-roboty` : "",
            }}
            onOpenIntegrations={onOpenIntegrations}
          />

          {formError && (
            <div className="rounded-2xl bg-red-50 px-4 py-3 text-xs font-semibold text-red-700">
              {formError}
            </div>
          )}

          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => setShowForm(false)}
              className="min-h-[48px] rounded-full border border-line bg-white px-5 text-xs font-bold text-muted"
            >
              Скасувати
            </button>
            <button
              type="submit"
              disabled={saving || uploadingCount > 0}
              className="flex min-h-[48px] flex-1 items-center justify-center gap-2 rounded-full bg-ink px-6 text-sm font-bold text-white shadow-pop disabled:opacity-50"
            >
              {saving ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" /> Зберігаємо…
                </>
              ) : editingWork ? (
                "Зберегти зміни"
              ) : selectedSocialIds.length > 0 ? (
                `Опублікувати + соцмережі (${selectedSocialIds.length})`
              ) : (
                "Опублікувати роботу"
              )}
            </button>
          </div>

          <SocialPublishResultsList
            results={lastSocialResults}
            onRetried={(updated) =>
              setLastSocialResults((prev) =>
                prev.map((r) => (r.id === updated.id ? updated : r)),
              )
            }
          />
        </form>
      )}

      {/* Search & visibility filter */}
      <div className="space-y-2 rounded-3xl border border-line bg-white p-3 shadow-sm">
        <div className="relative">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted" />
          <input
            type="text"
            placeholder="Пошук робіт або прив'язаних товарів..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="min-h-[42px] w-full rounded-2xl border border-line bg-surface pl-9 pr-3 text-xs text-ink focus:border-rose focus:outline-none"
          />
        </div>
        <div className="grid grid-cols-3 gap-1.5">
          {(
            [
              ["all", "Усі"],
              ["active", "На сайті"],
              ["draft", "Чернетки"],
            ] as const
          ).map(([key, label]) => (
            <button
              key={key}
              type="button"
              onClick={() => setVisibility(key)}
              className={`min-h-[38px] rounded-full text-xs font-bold ${
                visibility === key
                  ? "bg-ink text-white"
                  : "bg-surface text-muted"
              }`}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {/* Works list */}
      {loading ? (
        <div className="flex justify-center py-10">
          <Loader2 className="h-6 w-6 animate-spin text-rose-deep" />
        </div>
      ) : filteredWorks.length === 0 ? (
        <div className="rounded-3xl border border-dashed border-line bg-white p-8 text-center">
          <p className="text-sm font-bold text-ink">Робіт поки немає</p>
          <p className="mt-1 text-xs text-muted">
            Додайте перше живе фото виконаної композиції й прив&apos;яжіть його до товарів.
          </p>
        </div>
      ) : (
        <div className="space-y-3">
          {filteredWorks.map((work) => {
            const cover = work.images[0]?.variants["320w"];
            return (
              <article
                key={work.id}
                className="rounded-3xl border border-line bg-white p-3.5 shadow-sm"
              >
                <div className="flex gap-3">
                  {cover ? (
                    <img
                      src={cover}
                      alt={work.title}
                      className="h-24 w-20 shrink-0 rounded-2xl object-cover"
                    />
                  ) : (
                    <div className="flex h-24 w-20 shrink-0 items-center justify-center rounded-2xl bg-surface text-xl">
                      🎈
                    </div>
                  )}
                  <div className="min-w-0 flex-1">
                    <div className="flex items-start justify-between gap-2">
                      <h3 className="font-display text-sm font-bold leading-snug text-ink">
                        {work.title}
                      </h3>
                      <span
                        className={`shrink-0 rounded-full px-2 py-0.5 text-[10px] font-bold ${
                          work.is_active
                            ? "bg-emerald-100 text-emerald-800"
                            : "bg-zinc-100 text-zinc-600"
                        }`}
                      >
                        {work.is_active ? "На сайті" : "Чернетка"}
                      </span>
                    </div>
                    {work.description && (
                      <p className="mt-1 line-clamp-2 text-xs text-muted">
                        {work.description}
                      </p>
                    )}
                    <div className="mt-1.5 flex flex-wrap gap-1">
                      <span className="rounded-full bg-surface px-2 py-0.5 text-[10px] font-semibold text-muted">
                        📷 {work.images.length}
                      </span>
                      {work.products.map((p) => (
                        <span
                          key={p.id}
                          className="max-w-[160px] truncate rounded-full bg-accent-soft px-2 py-0.5 text-[10px] font-semibold text-rose-deep"
                        >
                          🔗 {p.name}
                        </span>
                      ))}
                    </div>
                  </div>
                </div>

                <div className="mt-3 flex flex-wrap gap-1.5 border-t border-line pt-2.5">
                  <button
                    type="button"
                    onClick={() => openEditForm(work)}
                    className="inline-flex min-h-[38px] items-center gap-1 rounded-full border border-line bg-surface px-3 text-xs font-bold text-ink"
                  >
                    <Pencil className="h-3.5 w-3.5" /> Редагувати
                  </button>
                  <button
                    type="button"
                    onClick={() => setShareTarget(work)}
                    className="inline-flex min-h-[38px] items-center gap-1 rounded-full bg-accent-soft px-3 text-xs font-bold text-rose-deep"
                  >
                    <Share2 className="h-3.5 w-3.5" /> Соцмережі
                  </button>
                  <button
                    type="button"
                    onClick={() => handleToggleActive(work)}
                    className="inline-flex min-h-[38px] items-center gap-1 rounded-full border border-line bg-white px-3 text-xs font-semibold text-muted"
                  >
                    {work.is_active ? (
                      <>
                        <EyeOff className="h-3.5 w-3.5" /> Сховати
                      </>
                    ) : (
                      <>
                        <Eye className="h-3.5 w-3.5" /> Показати
                      </>
                    )}
                  </button>
                  <button
                    type="button"
                    onClick={() => handleDelete(work)}
                    className="ml-auto inline-flex min-h-[38px] items-center gap-1 rounded-full border border-red-200 bg-red-50 px-3 text-xs font-bold text-red-700"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              </article>
            );
          })}
        </div>
      )}

      {shareTarget && (
        <SocialShareModal
          sourceType="work"
          sourceId={shareTarget.id}
          title={shareTarget.title}
          description={shareTarget.description}
          publicUrl={
            typeof window !== "undefined"
              ? `${window.location.origin}/nashi-roboty#${shareTarget.slug}`
              : ""
          }
          integrations={integrations}
          onClose={() => setShareTarget(null)}
          onOpenIntegrations={onOpenIntegrations}
        />
      )}
    </div>
  );
}
