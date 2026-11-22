"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import {
  ArrowDown,
  ArrowUp,
  ChevronLeft,
  Eye,
  EyeOff,
  ImagePlus,
  Loader2,
  Pencil,
  Plus,
  Trash2,
} from "lucide-react";

import {
  adminApi,
  type AdminSlideOut,
  type BannerImageOut,
  type SlidePayload,
  type SlideTone,
  type TagSummaryOut,
} from "@/shared/api/admin";
import {
  plainText,
  SLIDE_TONE_LABELS,
  slideToView,
  toneStyle,
  type SlideView,
} from "@/shared/lib/slides";
import { useAdminFeedback } from "@/shared/ui/AdminFeedback";
import { HeroSlider } from "@/widgets/hero/HeroSlider";

const INPUT =
  "mt-1 min-h-[44px] w-full rounded-xl border border-line bg-surface px-3 text-sm text-ink focus:border-rose focus:outline-none";

const TONES: SlideTone[] = ["blush", "lavender", "peach", "sky", "cream"];

interface PickedImage {
  id: string;
  image: BannerImageOut;
}

interface Draft {
  eyebrow: string;
  headline: string;
  subtitle: string;
  ctaLabel: string;
  ctaUrl: string;
  imageAlt: string;
  tone: SlideTone;
  isActive: boolean;
  photo: PickedImage | null;
  photoMobile: PickedImage | null;
}

function newDraft(): Draft {
  return {
    eyebrow: "",
    headline: "",
    subtitle: "",
    ctaLabel: "Обрати",
    ctaUrl: "/kulky",
    imageAlt: "",
    tone: "blush",
    isActive: true,
    photo: null,
    photoMobile: null,
  };
}

function draftFromSlide(slide: AdminSlideOut): Draft {
  return {
    eyebrow: slide.eyebrow,
    headline: slide.headline,
    subtitle: slide.subtitle,
    ctaLabel: slide.cta_label,
    ctaUrl: slide.cta_url,
    imageAlt: slide.image_alt,
    tone: slide.tone,
    isActive: slide.is_active,
    photo: slide.image ? { id: slide.media_id, image: slide.image } : null,
    photoMobile:
      slide.media_mobile_id && slide.image_mobile
        ? { id: slide.media_mobile_id, image: slide.image_mobile }
        : null,
  };
}

function toPayload(draft: Draft): SlidePayload | null {
  if (!draft.photo) return null;
  return {
    eyebrow: draft.eyebrow.trim(),
    headline: draft.headline.trim(),
    subtitle: draft.subtitle.trim(),
    cta_label: draft.ctaLabel.trim(),
    cta_url: draft.ctaUrl.trim(),
    media_id: draft.photo.id,
    media_mobile_id: draft.photoMobile?.id ?? null,
    image_alt: draft.imageAlt.trim(),
    tone: draft.tone,
    is_active: draft.isActive,
  };
}

function previewView(draft: Draft): SlideView {
  return {
    key: "preview",
    eyebrow: draft.eyebrow,
    headline: draft.headline || "Ваш *заголовок* тут",
    subtitle: draft.subtitle,
    ctaLabel: draft.ctaLabel,
    ctaUrl: "#",
    cta2Label: "",
    cta2Url: "",
    image: draft.photo?.image ?? null,
    imageMobile: draft.photoMobile?.image ?? null,
    imageAlt: draft.imageAlt,
    tone: draft.tone,
    campaignId: null,
  };
}

function Field({
  label,
  value,
  onChange,
  placeholder,
  hint,
  maxLength,
  multiline = false,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
  hint?: string;
  maxLength?: number;
  multiline?: boolean;
}) {
  return (
    <label className="block">
      <span className="text-xs font-semibold text-muted">{label}</span>
      {multiline ? (
        <textarea
          value={value}
          placeholder={placeholder}
          maxLength={maxLength}
          rows={3}
          onChange={(e) => onChange(e.target.value)}
          className={`${INPUT} py-2`}
        />
      ) : (
        <input
          type="text"
          value={value}
          placeholder={placeholder}
          maxLength={maxLength}
          onChange={(e) => onChange(e.target.value)}
          className={INPUT}
        />
      )}
      {hint && <span className="mt-0.5 block text-[11px] text-muted">{hint}</span>}
    </label>
  );
}

function PhotoPicker({
  label,
  photo,
  onChange,
  onError,
  optional = false,
}: {
  label: string;
  photo: PickedImage | null;
  onChange: (photo: PickedImage | null) => void;
  onError: (message: string) => void;
  optional?: boolean;
}) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [uploading, setUploading] = useState(false);

  const upload = async (file: File | undefined) => {
    if (!file) return;
    setUploading(true);
    try {
      const asset = await adminApi.uploadMedia(file);
      onChange({ id: asset.id, image: asset });
    } catch (err) {
      onError(err instanceof Error ? err.message : "Не вдалося завантажити фото");
    } finally {
      setUploading(false);
      if (inputRef.current) inputRef.current.value = "";
    }
  };

  const thumb = photo ? (photo.image.variants["320w"] ?? photo.image.variants.original) : null;

  return (
    <div>
      <span className="text-xs font-semibold text-muted">{label}</span>
      <input
        ref={inputRef}
        type="file"
        accept="image/jpeg,image/png,image/webp"
        onChange={(e) => void upload(e.target.files?.[0])}
        className="hidden"
      />
      <div className="mt-1 flex items-center gap-3">
        {thumb ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={thumb}
            alt=""
            className="h-20 w-16 rounded-b-xl rounded-t-full border border-line object-cover"
          />
        ) : (
          <div className="grid h-20 w-16 place-items-center rounded-b-xl rounded-t-full border border-dashed border-line text-muted">
            <ImagePlus className="h-5 w-5" />
          </div>
        )}
        <div className="flex flex-col gap-1.5">
          <button
            type="button"
            onClick={() => inputRef.current?.click()}
            disabled={uploading}
            className="inline-flex min-h-[36px] items-center gap-1.5 rounded-full bg-accent-soft px-3 text-xs font-bold text-rose-deep disabled:opacity-60"
          >
            {uploading ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : null}
            {photo ? "Замінити фото" : "Завантажити фото"}
          </button>
          {optional && photo && (
            <button
              type="button"
              onClick={() => onChange(null)}
              className="text-left text-[11px] font-semibold text-muted underline"
            >
              Прибрати
            </button>
          )}
        </div>
      </div>
    </div>
  );
}

function SlideForm({
  slide,
  tags,
  onBack,
  onSaved,
}: {
  slide: AdminSlideOut | null;
  tags: TagSummaryOut[];
  onBack: () => void;
  onSaved: () => void;
}) {
  const [draft, setDraft] = useState<Draft>(() => (slide ? draftFromSlide(slide) : newDraft()));
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const { run } = useAdminFeedback();
  const set = <K extends keyof Draft>(key: K, value: Draft[K]) =>
    setDraft((prev) => ({ ...prev, [key]: value }));

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    if (saving) return;
    const payload = toPayload(draft);
    if (!payload) {
      setError("Додайте фото слайда");
      return;
    }
    setSaving(true);
    setError(null);
    const result = await run(
      slide ? "Зберігаємо слайд…" : "Додаємо слайд…",
      () =>
        slide
          ? adminApi.updateSlide(slide.id, payload)
          : adminApi.createSlide(payload),
      {
        success: slide ? "Слайд збережено" : "Слайд додано на головну",
        errorFallback: "Не вдалося зберегти",
      }
    );
    setSaving(false);
    if (!result.ok) {
      setError(result.error);
      return;
    }
    onSaved();
  };

  return (
    <form onSubmit={save} className="space-y-4 pb-24">
      <button
        type="button"
        onClick={onBack}
        className="inline-flex items-center gap-1 text-xs font-bold text-muted"
      >
        <ChevronLeft className="h-4 w-4" /> До слайдів
      </button>

      <section className="space-y-1.5">
        <h3 className="text-xs font-bold uppercase tracking-wide text-muted">Так це побачать клієнти</h3>
        <div className="overflow-hidden rounded-2xl border border-line bg-surface pb-4">
          <HeroSlider slides={[previewView(draft)]} />
        </div>
      </section>

      <div className="grid grid-cols-2 gap-3">
        <PhotoPicker
          label="Фото (вертикальне) *"
          photo={draft.photo}
          onChange={(p) => set("photo", p)}
          onError={setError}
        />
        <PhotoPicker
          label="Фото для телефона"
          photo={draft.photoMobile}
          onChange={(p) => set("photoMobile", p)}
          onError={setError}
          optional
        />
      </div>

      <Field
        label="Надпис над заголовком"
        value={draft.eyebrow}
        onChange={(v) => set("eyebrow", v)}
        placeholder="Для неї"
        maxLength={40}
        hint="Також це назва вкладки під слайдером"
      />
      <Field
        label="Заголовок *"
        value={draft.headline}
        onChange={(v) => set("headline", v)}
        placeholder="Кульки, що *закохують* з першого погляду"
        maxLength={120}
        hint="Слово в *зірочках* стане ніжним курсивом-акцентом"
      />
      <Field
        label="Підзаголовок"
        value={draft.subtitle}
        onChange={(v) => set("subtitle", v)}
        placeholder="Букети з кульок, коробки-сюрпризи й серця — зберемо з любов'ю"
        maxLength={300}
        multiline
      />

      <div className="grid grid-cols-2 gap-3">
        <Field
          label="Текст кнопки"
          value={draft.ctaLabel}
          onChange={(v) => set("ctaLabel", v)}
          placeholder="Обрати"
          maxLength={40}
        />
        <Field
          label="Посилання"
          value={draft.ctaUrl}
          onChange={(v) => set("ctaUrl", v)}
          placeholder="/kulky/dlia-nei"
        />
      </div>
      {tags.length > 0 && (
        <label className="block">
          <span className="text-xs font-semibold text-muted">Або оберіть підбірку для кнопки</span>
          <select
            value=""
            onChange={(e) => e.target.value && set("ctaUrl", `/kulky/${e.target.value}`)}
            className={INPUT}
          >
            <option value="">— підбірка —</option>
            {tags.map((tag) => (
              <option key={tag.slug} value={tag.slug}>
                {tag.name}
              </option>
            ))}
          </select>
        </label>
      )}

      <div>
        <span className="text-xs font-semibold text-muted">Колір фону</span>
        <div className="mt-1.5 flex flex-wrap gap-2">
          {TONES.map((tone) => (
            <button
              key={tone}
              type="button"
              onClick={() => set("tone", tone)}
              aria-pressed={draft.tone === tone}
              className={`flex items-center gap-2 rounded-full border px-3 py-1.5 text-xs font-bold ${
                draft.tone === tone ? "border-ink text-ink" : "border-line text-muted"
              }`}
            >
              <span
                className="h-5 w-5 rounded-full border border-white shadow-sm"
                style={{ background: toneStyle(tone).background }}
              />
              {SLIDE_TONE_LABELS[tone]}
            </button>
          ))}
        </div>
      </div>

      <Field
        label="Опис фото (для Google і незрячих)"
        value={draft.imageAlt}
        onChange={(v) => set("imageAlt", v)}
        placeholder="Рожеві кульки-серця в небі"
        maxLength={255}
      />

      <label className="flex items-center gap-2 text-sm font-semibold text-ink">
        <input
          type="checkbox"
          checked={draft.isActive}
          onChange={(e) => set("isActive", e.target.checked)}
          className="h-5 w-5 accent-rose-deep"
        />
        Показувати на сайті
      </label>

      {error && (
        <p className="rounded-xl bg-red-50 px-3 py-2 text-xs font-semibold text-red-700">{error}</p>
      )}
      <button
        type="submit"
        disabled={saving}
        className="inline-flex min-h-[48px] w-full items-center justify-center gap-2 rounded-full bg-rose-deep text-sm font-bold text-white disabled:opacity-60"
      >
        {saving ? (
          <>
            <Loader2 className="h-4 w-4 animate-spin" /> Зберігаємо…
          </>
        ) : slide ? (
          "Зберегти"
        ) : (
          "Додати слайд"
        )}
      </button>
    </form>
  );
}

/** Admin: the evergreen home slider (specs/018-home-slider). */
export function SlidesTab() {
  const [slides, setSlides] = useState<AdminSlideOut[]>([]);
  const [tags, setTags] = useState<TagSummaryOut[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [editing, setEditing] = useState<AdminSlideOut | "new" | null>(null);
  const { run: runFeedback } = useAdminFeedback();

  const load = useCallback(async () => {
    setError(null);
    try {
      const [page, tagList] = await Promise.all([adminApi.listSlides(), adminApi.listTags()]);
      setSlides(page.items);
      setTags(tagList);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Не вдалося завантажити слайди");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const run = async (
    key: string,
    action: () => Promise<unknown>,
    feedback: { message: string; success: string }
  ) => {
    if (busy !== null) return;
    setBusy(key);
    setError(null);
    const result = await runFeedback(feedback.message, action, {
      success: feedback.success,
      errorFallback: "Дію не виконано",
    });
    setBusy(null);
    if (result.ok) await load();
    else setError(result.error);
  };

  const move = (index: number, delta: number) => {
    const target = index + delta;
    if (target < 0 || target >= slides.length) return;
    const ids = slides.map((s) => s.id);
    [ids[index], ids[target]] = [ids[target], ids[index]];
    void run(`move:${slides[index].id}`, () => adminApi.reorderSlides(ids), {
      message: "Змінюємо порядок слайдів…",
      success: "Порядок слайдів оновлено",
    });
  };

  const remove = (slide: AdminSlideOut) => {
    if (!window.confirm(`Видалити слайд «${plainText(slide.headline)}»?`)) return;
    void run(slide.id, () => adminApi.deleteSlide(slide.id), {
      message: "Видаляємо слайд…",
      success: "Слайд видалено",
    });
  };

  if (editing) {
    return (
      <SlideForm
        slide={editing === "new" ? null : editing}
        tags={tags}
        onBack={() => setEditing(null)}
        onSaved={() => {
          setEditing(null);
          void load();
        }}
      />
    );
  }

  const live = slides
    .filter((s) => s.is_active && s.image)
    .map((s) => slideToView({ ...s, image: s.image as BannerImageOut }));

  return (
    <div className="space-y-4 pb-24">
      <p className="text-xs leading-relaxed text-muted">
        Постійні слайди головної: ідуть по колу за порядком нижче. Якщо зараз діє святковий
        банер, він автоматично стає першим слайдом.
      </p>

      {loading ? (
        <div className="flex justify-center py-10">
          <Loader2 className="h-6 w-6 animate-spin text-muted" />
        </div>
      ) : (
        <>
          {live.length > 0 && (
            <section className="space-y-1.5">
              <h3 className="text-xs font-bold uppercase tracking-wide text-muted">Зараз на сайті</h3>
              <div className="overflow-hidden rounded-2xl border border-line bg-surface pb-4">
                <HeroSlider slides={live} />
              </div>
            </section>
          )}

          <ul className="space-y-2">
            {slides.map((slide, i) => {
              const thumb = slide.image?.variants["320w"] ?? slide.image?.variants.original;
              return (
                <li
                  key={slide.id}
                  className={`flex items-center gap-3 rounded-2xl border border-line bg-white p-2.5 ${slide.is_active ? "" : "opacity-60"}`}
                >
                  <div className="flex flex-col">
                    <button
                      type="button"
                      aria-label="Вище"
                      disabled={i === 0 || busy !== null}
                      onClick={() => move(i, -1)}
                      className="grid h-8 w-8 place-items-center rounded-full text-muted disabled:opacity-30"
                    >
                      <ArrowUp className="h-4 w-4" />
                    </button>
                    <button
                      type="button"
                      aria-label="Нижче"
                      disabled={i === slides.length - 1 || busy !== null}
                      onClick={() => move(i, 1)}
                      className="grid h-8 w-8 place-items-center rounded-full text-muted disabled:opacity-30"
                    >
                      <ArrowDown className="h-4 w-4" />
                    </button>
                  </div>
                  {thumb ? (
                    // eslint-disable-next-line @next/next/no-img-element
                    <img
                      src={thumb}
                      alt=""
                      className="h-16 w-12 shrink-0 rounded-b-lg rounded-t-full object-cover"
                      style={{ background: toneStyle(slide.tone).background }}
                    />
                  ) : (
                    <div className="h-16 w-12 shrink-0 rounded-b-lg rounded-t-full bg-line" />
                  )}
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-[11px] font-bold uppercase tracking-wide text-rose">
                      {slide.eyebrow || SLIDE_TONE_LABELS[slide.tone]}
                    </p>
                    <p className="line-clamp-2 text-sm font-bold leading-snug text-ink">
                      {plainText(slide.headline)}
                    </p>
                    {!slide.is_active && <p className="text-[11px] text-muted">Приховано</p>}
                  </div>
                  <div className="flex shrink-0 items-center">
                    <button
                      type="button"
                      aria-label={slide.is_active ? "Приховати" : "Показати"}
                      disabled={busy !== null}
                      onClick={() =>
                        void run(
                          slide.id,
                          () =>
                            adminApi.updateSlide(slide.id, {
                              is_active: !slide.is_active,
                            }),
                          {
                            message: slide.is_active
                              ? "Ховаємо слайд…"
                              : "Показуємо слайд…",
                            success: slide.is_active
                              ? "Слайд приховано"
                              : "Слайд знову на головній",
                          }
                        )
                      }
                      className="grid h-9 w-9 place-items-center rounded-full text-muted hover:text-ink"
                    >
                      {busy === slide.id ? (
                        <Loader2 className="h-4 w-4 animate-spin" />
                      ) : slide.is_active ? (
                        <Eye className="h-4 w-4" />
                      ) : (
                        <EyeOff className="h-4 w-4" />
                      )}
                    </button>
                    <button
                      type="button"
                      aria-label="Редагувати"
                      onClick={() => setEditing(slide)}
                      className="grid h-9 w-9 place-items-center rounded-full text-muted hover:text-ink"
                    >
                      <Pencil className="h-4 w-4" />
                    </button>
                    <button
                      type="button"
                      aria-label="Видалити"
                      disabled={busy !== null}
                      onClick={() => remove(slide)}
                      className="grid h-9 w-9 place-items-center rounded-full text-muted hover:text-red-700"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </li>
              );
            })}
          </ul>

          {slides.length === 0 && (
            <p className="rounded-2xl border border-dashed border-line p-6 text-center text-sm text-muted">
              Слайдів ще немає — на головній показується стандартний банер.
            </p>
          )}
        </>
      )}

      {error && (
        <p className="rounded-xl bg-red-50 px-3 py-2 text-xs font-semibold text-red-700">{error}</p>
      )}

      <button
        type="button"
        onClick={() => setEditing("new")}
        className="inline-flex min-h-[48px] w-full items-center justify-center gap-2 rounded-full bg-rose-deep text-sm font-bold text-white"
      >
        <Plus className="h-4 w-4" /> Додати слайд
      </button>
    </div>
  );
}
