"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  CheckCircle2,
  ExternalLink,
  History,
  KeyRound,
  Loader2,
  Pencil,
  Plug,
  Plus,
  RefreshCw,
  Trash2,
  X,
  XCircle,
} from "lucide-react";

import {
  adminApi,
  IntegrationOut,
  IntegrationProvider,
  SocialPublicationOut,
} from "@/shared/api/admin";
import {
  getProviderMeta,
  PROVIDERS,
  publicationStatusLabel,
  validateIntegrationForm,
} from "@/shared/lib/integrations";
import { useAdminFeedback } from "@/shared/ui/AdminFeedback";

interface IntegrationsTabProps {
  integrations: IntegrationOut[];
  onIntegrationsChanged: (next: IntegrationOut[]) => void;
}

const CAPTION_VARS = ["{name}", "{price}", "{description}", "{url}"];

export function IntegrationsTab({
  integrations,
  onIntegrationsChanged,
}: IntegrationsTabProps) {
  const [section, setSection] = useState<"channels" | "history">("channels");
  const [showForm, setShowForm] = useState(false);
  const [editing, setEditing] = useState<IntegrationOut | null>(null);

  // Form fields
  const [provider, setProvider] = useState<IntegrationProvider>("instagram");
  const [name, setName] = useState("");
  const [accountId, setAccountId] = useState("");
  const [endpointUrl, setEndpointUrl] = useState("");
  const [httpMethod, setHttpMethod] = useState("POST");
  const [authHeaderName, setAuthHeaderName] = useState("Authorization");
  const [privacyLevel, setPrivacyLevel] = useState("PUBLIC_TO_EVERYONE");
  const [postMode, setPostMode] = useState("DIRECT_POST");
  const [secret, setSecret] = useState("");
  const [clearSecret, setClearSecret] = useState(false);
  const [captionTemplate, setCaptionTemplate] = useState("");
  const [isEnabled, setIsEnabled] = useState(true);
  const [autoSelect, setAutoSelect] = useState(true);
  const [dryRun, setDryRun] = useState(false);
  const [saving, setSaving] = useState(false);
  const [testingId, setTestingId] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);

  // Publication history
  const [publications, setPublications] = useState<SocialPublicationOut[]>([]);
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [retryingId, setRetryingId] = useState<string | null>(null);

  const { run, notify } = useAdminFeedback();

  const loadHistory = useCallback(async () => {
    setLoadingHistory(true);
    try {
      const page = await adminApi.listSocialPublications({ limit: 50 });
      setPublications(page.items);
    } catch (err) {
      notify(
        err instanceof Error ? err.message : "Не вдалося завантажити журнал",
        "error",
      );
    } finally {
      setLoadingHistory(false);
    }
  }, [notify]);

  useEffect(() => {
    if (section === "history") {
      void loadHistory();
    }
  }, [section, loadHistory]);

  const openCreate = (presetProvider: IntegrationProvider = "instagram") => {
    setEditing(null);
    setProvider(presetProvider);
    setName(getProviderMeta(presetProvider).label);
    setAccountId("");
    setEndpointUrl("");
    setHttpMethod("POST");
    setAuthHeaderName("Authorization");
    setPrivacyLevel("PUBLIC_TO_EVERYONE");
    setPostMode("DIRECT_POST");
    setSecret("");
    setClearSecret(false);
    setCaptionTemplate("");
    setIsEnabled(true);
    setAutoSelect(true);
    setDryRun(false);
    setFormError(null);
    setShowForm(true);
  };

  const openEdit = (item: IntegrationOut) => {
    setEditing(item);
    setProvider(item.provider);
    setName(item.name);
    setAccountId(item.config.account_id || "");
    setEndpointUrl(item.config.endpoint_url || "");
    setHttpMethod(item.config.http_method || "POST");
    setAuthHeaderName(item.config.auth_header_name || "Authorization");
    setPrivacyLevel(item.config.privacy_level || "PUBLIC_TO_EVERYONE");
    setPostMode(item.config.post_mode || "DIRECT_POST");
    setSecret("");
    setClearSecret(false);
    setCaptionTemplate(item.caption_template || "");
    setIsEnabled(item.is_enabled);
    setAutoSelect(item.auto_select);
    setDryRun(item.dry_run);
    setFormError(null);
    setShowForm(true);
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (saving) return;
    const err = validateIntegrationForm({
      name,
      provider,
      accountId,
      endpointUrl,
      secret,
      hasExistingSecret: Boolean(editing?.has_secret) && !clearSecret,
      dryRun,
    });
    if (err) {
      setFormError(err);
      notify(err, "error");
      return;
    }

    const config: Record<string, string> = {};
    if (provider === "webhook") {
      config.endpoint_url = endpointUrl.trim();
      config.http_method = httpMethod;
      if (authHeaderName.trim()) config.auth_header_name = authHeaderName.trim();
    } else {
      config.account_id = accountId.trim();
      if (provider === "tiktok") {
        config.privacy_level = privacyLevel;
        config.post_mode = postMode;
      }
    }

    setFormError(null);
    setSaving(true);
    const res = await run(
      editing ? "Оновлюємо інтеграцію…" : "Додаємо інтеграцію…",
      () =>
        editing
          ? adminApi.updateIntegration(editing.id, {
              name: name.trim(),
              is_enabled: isEnabled,
              auto_select: autoSelect,
              dry_run: dryRun,
              caption_template: captionTemplate.trim(),
              config,
              secret: secret.trim() || undefined,
              clear_secret: clearSecret,
            })
          : adminApi.createIntegration({
              name: name.trim(),
              provider,
              is_enabled: isEnabled,
              auto_select: autoSelect,
              dry_run: dryRun,
              caption_template: captionTemplate.trim(),
              config,
              secret: secret.trim() || undefined,
            }),
      {
        success: editing ? "Інтеграцію оновлено" : "Нову інтеграцію додано",
        errorFallback: "Не вдалося зберегти інтеграцію",
      },
    );
    setSaving(false);
    if (!res.ok) {
      setFormError(res.error);
      return;
    }

    const saved = res.value;
    const next = editing
      ? integrations.map((i) => (i.id === saved.id ? saved : i))
      : [saved, ...integrations];
    onIntegrationsChanged(next);
    setShowForm(false);
  };

  const handleTest = async (item: IntegrationOut) => {
    if (testingId) return;
    setTestingId(item.id);
    const res = await run(
      `Перевіряємо ${item.name}…`,
      () => adminApi.testIntegration(item.id),
      { errorFallback: "Не вдалося перевірити підключення" },
    );
    setTestingId(null);
    if (res.ok) {
      notify(res.value.message, res.value.ok ? "success" : "error");
      onIntegrationsChanged(
        integrations.map((i) =>
          i.id === item.id
            ? {
                ...i,
                last_test_ok: res.value.ok,
                last_test_message: res.value.message,
                last_tested_at: res.value.checked_at,
              }
            : i,
        ),
      );
    }
  };

  const handleToggleEnabled = async (item: IntegrationOut) => {
    const res = await run(
      item.is_enabled ? "Вимикаємо інтеграцію…" : "Вмикаємо інтеграцію…",
      () => adminApi.updateIntegration(item.id, { is_enabled: !item.is_enabled }),
      {
        success: item.is_enabled ? `${item.name} вимкнено` : `${item.name} увімкнено`,
        errorFallback: "Не вдалося оновити статус",
      },
    );
    if (res.ok) {
      onIntegrationsChanged(
        integrations.map((i) => (i.id === item.id ? res.value : i)),
      );
    }
  };

  const handleDelete = async (item: IntegrationOut) => {
    if (!window.confirm(`Видалити інтеграцію «${item.name}»? Історія публікацій збережеться.`)) {
      return;
    }
    const res = await run(
      "Видаляємо інтеграцію…",
      () => adminApi.deleteIntegration(item.id),
      {
        success: "Інтеграцію видалено",
        errorFallback: "Не вдалося видалити інтеграцію",
      },
    );
    if (res.ok) {
      onIntegrationsChanged(integrations.filter((i) => i.id !== item.id));
    }
  };

  const handleRetryPub = async (pub: SocialPublicationOut) => {
    if (retryingId) return;
    setRetryingId(pub.id);
    const res = await run(
      "Повторюємо публікацію…",
      () => adminApi.retrySocialPublication(pub.id),
      { errorFallback: "Повтор не вдався" },
    );
    setRetryingId(null);
    if (res.ok) {
      setPublications((prev) =>
        prev.map((p) => (p.id === pub.id ? res.value : p)),
      );
      notify(
        res.value.status === "failed"
          ? res.value.error_message || "Помилка публікації"
          : `Опубліковано в ${res.value.integration_name}`,
        res.value.status === "failed" ? "error" : "success",
      );
    }
  };

  const meta = getProviderMeta(provider);

  return (
    <div className="space-y-4 pb-28">
      {/* Sub-navigation: Channels vs Publication History */}
      <div className="grid grid-cols-2 gap-2 rounded-3xl border border-line bg-white p-1.5 shadow-sm">
        <button
          type="button"
          onClick={() => setSection("channels")}
          className={`inline-flex min-h-[42px] items-center justify-center gap-1.5 rounded-2xl text-xs font-bold ${
            section === "channels" ? "bg-ink text-white" : "text-muted"
          }`}
        >
          <Plug className="h-4 w-4" /> Інтеграції ({integrations.length})
        </button>
        <button
          type="button"
          onClick={() => setSection("history")}
          className={`inline-flex min-h-[42px] items-center justify-center gap-1.5 rounded-2xl text-xs font-bold ${
            section === "history" ? "bg-ink text-white" : "text-muted"
          }`}
        >
          <History className="h-4 w-4" /> Журнал публікацій
        </button>
      </div>

      {section === "channels" && (
        <>
          {/* Quick Add Provider Bar */}
          <section className="rounded-3xl border border-line bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between gap-2">
              <div>
                <h2 className="font-display text-base font-bold text-ink">
                  Підключити нову інтеграцію
                </h2>
                <p className="text-xs text-muted">
                  Додавайте акаунти Instagram, Facebook, TikTok, Telegram або власні Webhook-канали
                </p>
              </div>
              {showForm && (
                <button
                  type="button"
                  onClick={() => setShowForm(false)}
                  className="inline-flex h-9 w-9 items-center justify-center rounded-full border border-line bg-surface text-muted"
                >
                  <X className="h-4 w-4" />
                </button>
              )}
            </div>

            <div className="mt-3 flex flex-wrap gap-2">
              {PROVIDERS.map((p) => (
                <button
                  key={p.provider}
                  type="button"
                  onClick={() => openCreate(p.provider)}
                  className="inline-flex min-h-[40px] items-center gap-1.5 rounded-full border border-line bg-surface px-3.5 text-xs font-bold text-ink hover:border-rose"
                >
                  <Plus className="h-3.5 w-3.5 text-rose-deep" /> {p.shortLabel}
                </button>
              ))}
            </div>
          </section>

          {/* Create / Edit Form */}
          {showForm && (
            <form
              onSubmit={handleSave}
              className="space-y-3 rounded-3xl border border-rose/40 bg-white p-4 shadow-sm"
            >
              <div className="flex items-center justify-between">
                <h3 className="font-display text-base font-bold text-ink">
                  {editing ? `Редагувати «${editing.name}»` : `Нова інтеграція: ${meta.label}`}
                </h3>
                <span className={`rounded-full border px-2.5 py-0.5 text-[11px] font-bold ${meta.badgeClass}`}>
                  {meta.shortLabel}
                </span>
              </div>
              <p className="text-xs text-muted">{meta.helpText}</p>

              {!editing && (
                <div>
                  <label className="block text-xs font-semibold text-muted">Тип платформи</label>
                  <select
                    value={provider}
                    onChange={(e) => {
                      const nextProv = e.target.value as IntegrationProvider;
                      setProvider(nextProv);
                      setName(getProviderMeta(nextProv).label);
                    }}
                    className="mt-1 min-h-[44px] w-full rounded-2xl border border-line bg-surface px-3 text-sm font-semibold text-ink"
                  >
                    {PROVIDERS.map((p) => (
                      <option key={p.provider} value={p.provider}>
                        {p.label}
                      </option>
                    ))}
                  </select>
                </div>
              )}

              <div>
                <label className="block text-xs font-semibold text-muted">
                  Назва каналу в адмінці *
                </label>
                <input
                  type="text"
                  required
                  maxLength={120}
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Напр.: Instagram Основний"
                  className="mt-1 min-h-[44px] w-full rounded-2xl border border-line bg-surface px-3.5 text-sm text-ink focus:border-rose focus:outline-none"
                />
              </div>

              {provider === "webhook" ? (
                <>
                  <div>
                    <label className="block text-xs font-semibold text-muted">
                      {meta.accountLabel} *
                    </label>
                    <input
                      type="url"
                      required
                      value={endpointUrl}
                      onChange={(e) => setEndpointUrl(e.target.value)}
                      placeholder={meta.accountPlaceholder}
                      className="mt-1 min-h-[44px] w-full rounded-2xl border border-line bg-surface px-3.5 text-sm text-ink focus:border-rose focus:outline-none"
                    />
                  </div>
                  <div className="grid grid-cols-2 gap-2">
                    <div>
                      <label className="block text-xs font-semibold text-muted">HTTP метод</label>
                      <select
                        value={httpMethod}
                        onChange={(e) => setHttpMethod(e.target.value)}
                        className="mt-1 min-h-[44px] w-full rounded-2xl border border-line bg-surface px-3 text-sm text-ink"
                      >
                        <option value="POST">POST</option>
                        <option value="PUT">PUT</option>
                      </select>
                    </div>
                    <div>
                      <label className="block text-xs font-semibold text-muted">
                        Заголовок авторизації
                      </label>
                      <input
                        type="text"
                        value={authHeaderName}
                        onChange={(e) => setAuthHeaderName(e.target.value)}
                        placeholder="Authorization"
                        className="mt-1 min-h-[44px] w-full rounded-2xl border border-line bg-surface px-3 text-sm text-ink"
                      />
                    </div>
                  </div>
                </>
              ) : (
                <>
                  <div>
                    <label className="block text-xs font-semibold text-muted">
                      {meta.accountLabel} *
                    </label>
                    <input
                      type="text"
                      required
                      value={accountId}
                      onChange={(e) => setAccountId(e.target.value)}
                      placeholder={meta.accountPlaceholder}
                      className="mt-1 min-h-[44px] w-full rounded-2xl border border-line bg-surface px-3.5 text-sm text-ink focus:border-rose focus:outline-none"
                    />
                  </div>

                  {provider === "tiktok" && (
                    <div className="grid grid-cols-2 gap-2">
                      <div>
                        <label className="block text-xs font-semibold text-muted">Приватність</label>
                        <select
                          value={privacyLevel}
                          onChange={(e) => setPrivacyLevel(e.target.value)}
                          className="mt-1 min-h-[44px] w-full rounded-2xl border border-line bg-surface px-2.5 text-xs font-semibold text-ink"
                        >
                          <option value="PUBLIC_TO_EVERYONE">Усім (Public)</option>
                          <option value="FOLLOWER_OF_CREATOR">Підписникам</option>
                          <option value="MUTUAL_FOLLOW_FRIENDS">Друзям</option>
                          <option value="SELF_ONLY">Лише мені (приватно)</option>
                        </select>
                      </div>
                      <div>
                        <label className="block text-xs font-semibold text-muted">Режим TikTok</label>
                        <select
                          value={postMode}
                          onChange={(e) => setPostMode(e.target.value)}
                          className="mt-1 min-h-[44px] w-full rounded-2xl border border-line bg-surface px-2.5 text-xs font-semibold text-ink"
                        >
                          <option value="DIRECT_POST">Пряма публікація</option>
                          <option value="MEDIA_UPLOAD">У чернетки TikTok</option>
                        </select>
                      </div>
                    </div>
                  )}
                </>
              )}

              <div>
                <div className="flex items-center justify-between">
                  <label className="text-xs font-semibold text-muted">
                    {meta.secretLabel} {meta.secretRequired && !dryRun ? "*" : ""}
                  </label>
                  {editing?.has_secret && (
                    <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-emerald-700">
                      <KeyRound className="h-3 w-3" /> Збережено ({editing.secret_hint})
                    </span>
                  )}
                </div>
                <input
                  type="password"
                  autoComplete="new-password"
                  value={secret}
                  onChange={(e) => {
                    setSecret(e.target.value);
                    if (e.target.value) setClearSecret(false);
                  }}
                  placeholder={
                    editing?.has_secret
                      ? "Залиште порожнім, щоб зберегти поточний токен"
                      : meta.secretPlaceholder
                  }
                  className="mt-1 min-h-[44px] w-full rounded-2xl border border-line bg-surface px-3.5 text-sm text-ink focus:border-rose focus:outline-none"
                />
                {editing?.has_secret && (
                  <label className="mt-1.5 flex items-center gap-2 text-[11px] text-muted">
                    <input
                      type="checkbox"
                      checked={clearSecret}
                      onChange={(e) => setClearSecret(e.target.checked)}
                    />
                    Очистити збережений токен
                  </label>
                )}
              </div>

              <div>
                <div className="flex flex-wrap items-center justify-between gap-1">
                  <label className="text-xs font-semibold text-muted">
                    Шаблон тексту поста (опційно)
                  </label>
                  <div className="flex flex-wrap gap-1">
                    {CAPTION_VARS.map((v) => (
                      <button
                        key={v}
                        type="button"
                        onClick={() => setCaptionTemplate((prev) => `${prev}${prev ? " " : ""}${v}`)}
                        className="rounded-full bg-surface px-2 py-0.5 text-[10px] font-bold text-rose-deep"
                      >
                        {v}
                      </button>
                    ))}
                  </div>
                </div>
                <textarea
                  rows={2}
                  value={captionTemplate}
                  onChange={(e) => setCaptionTemplate(e.target.value)}
                  placeholder="🎈 {name} — {price}&#10;{description}&#10;{url}"
                  className="mt-1 w-full rounded-2xl border border-line bg-surface p-3 text-xs text-ink focus:border-rose focus:outline-none"
                />
              </div>

              <div className="space-y-2 rounded-2xl bg-surface p-3 text-xs font-semibold text-ink">
                <label className="flex min-h-[34px] items-center gap-2.5">
                  <input
                    type="checkbox"
                    checked={isEnabled}
                    onChange={(e) => setIsEnabled(e.target.checked)}
                    className="h-4 w-4 accent-rose-deep"
                  />
                  Інтеграція активна (доступна при публікації)
                </label>
                <label className="flex min-h-[34px] items-center gap-2.5">
                  <input
                    type="checkbox"
                    checked={autoSelect}
                    onChange={(e) => setAutoSelect(e.target.checked)}
                    className="h-4 w-4 accent-rose-deep"
                  />
                  Обирати автоматично за замовчуванням
                </label>
                <label className="flex min-h-[34px] items-center gap-2.5">
                  <input
                    type="checkbox"
                    checked={dryRun}
                    onChange={(e) => setDryRun(e.target.checked)}
                    className="h-4 w-4 accent-rose-deep"
                  />
                  Тестовий режим (dry-run — без реальної відправки в соцмережу)
                </label>
              </div>

              {formError && (
                <div className="rounded-2xl bg-red-50 px-3.5 py-2.5 text-xs font-semibold text-red-700">
                  {formError}
                </div>
              )}

              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() => setShowForm(false)}
                  className="min-h-[46px] rounded-full border border-line bg-surface px-4 text-xs font-bold text-muted"
                >
                  Скасувати
                </button>
                <button
                  type="submit"
                  disabled={saving}
                  className="flex min-h-[46px] flex-1 items-center justify-center gap-2 rounded-full bg-ink px-5 text-xs font-bold text-white disabled:opacity-50"
                >
                  {saving ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" /> Зберігаємо…
                    </>
                  ) : editing ? (
                    "Зберегти налаштування"
                  ) : (
                    "Створити інтеграцію"
                  )}
                </button>
              </div>
            </form>
          )}

          {/* List of configured integrations */}
          {integrations.length === 0 ? (
            <div className="rounded-3xl border border-dashed border-line bg-white p-8 text-center">
              <p className="text-sm font-bold text-ink">Інтеграцій поки немає</p>
              <p className="mt-1 text-xs text-muted">
                Натисніть кнопку вище, щоб підключити Instagram, Facebook, TikTok, Telegram або Webhook.
              </p>
            </div>
          ) : (
            <div className="space-y-3">
              {integrations.map((item) => {
                const pMeta = getProviderMeta(item.provider);
                const endpointOrAccount =
                  item.provider === "webhook"
                    ? item.config.endpoint_url
                    : item.config.account_id;
                return (
                  <article
                    key={item.id}
                    className="rounded-3xl border border-line bg-white p-4 shadow-sm"
                  >
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <div>
                        <div className="flex flex-wrap items-center gap-1.5">
                          <span
                            className={`rounded-full border px-2.5 py-0.5 text-[10px] font-bold ${pMeta.badgeClass}`}
                          >
                            {pMeta.shortLabel}
                          </span>
                          <h3 className="font-display text-sm font-bold text-ink">
                            {item.name}
                          </h3>
                          {item.dry_run && (
                            <span className="rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-bold text-amber-800">
                              dry-run
                            </span>
                          )}
                        </div>
                        <p className="mt-1 break-all text-xs text-muted">
                          {endpointOrAccount}
                        </p>
                      </div>
                      <button
                        type="button"
                        onClick={() => handleToggleEnabled(item)}
                        className={`min-h-[34px] rounded-full px-3 text-[11px] font-bold ${
                          item.is_enabled
                            ? "bg-emerald-100 text-emerald-800"
                            : "bg-zinc-100 text-zinc-600"
                        }`}
                      >
                        {item.is_enabled ? "Увімкнено" : "Вимкнено"}
                      </button>
                    </div>

                    <div className="mt-2 flex flex-wrap items-center gap-2 text-[11px] text-muted">
                      <span className="inline-flex items-center gap-1">
                        <KeyRound className="h-3 w-3" />
                        {item.has_secret ? `Токен ${item.secret_hint}` : "Без токена"}
                      </span>
                      {item.auto_select && (
                        <span className="rounded-full bg-accent-soft px-2 py-0.5 font-semibold text-rose-deep">
                          За замовчуванням
                        </span>
                      )}
                    </div>

                    {item.last_test_ok !== null && (
                      <div
                        className={`mt-2.5 flex items-start gap-1.5 rounded-2xl px-3 py-2 text-[11px] font-semibold ${
                          item.last_test_ok
                            ? "bg-emerald-50 text-emerald-800"
                            : "bg-red-50 text-red-700"
                        }`}
                      >
                        {item.last_test_ok ? (
                          <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                        ) : (
                          <XCircle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                        )}
                        <span>{item.last_test_message}</span>
                      </div>
                    )}

                    <div className="mt-3 flex flex-wrap gap-1.5 border-t border-line pt-2.5">
                      <button
                        type="button"
                        disabled={testingId === item.id}
                        onClick={() => handleTest(item)}
                        className="inline-flex min-h-[38px] items-center gap-1 rounded-full bg-ink px-3.5 text-xs font-bold text-white disabled:opacity-50"
                      >
                        {testingId === item.id ? (
                          <Loader2 className="h-3.5 w-3.5 animate-spin" />
                        ) : (
                          <Plug className="h-3.5 w-3.5" />
                        )}
                        Перевірити
                      </button>
                      <button
                        type="button"
                        onClick={() => openEdit(item)}
                        className="inline-flex min-h-[38px] items-center gap-1 rounded-full border border-line bg-surface px-3 text-xs font-bold text-ink"
                      >
                        <Pencil className="h-3.5 w-3.5" /> Редагувати
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDelete(item)}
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
        </>
      )}

      {section === "history" && (
        <section className="space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="font-display text-base font-bold text-ink">
              Останні публікації в соцмережі
            </h2>
            <button
              type="button"
              onClick={() => void loadHistory()}
              className="inline-flex min-h-[38px] items-center gap-1 rounded-full border border-line bg-white px-3 text-xs font-bold text-ink"
            >
              <RefreshCw className="h-3.5 w-3.5" /> Оновити
            </button>
          </div>

          {loadingHistory ? (
            <div className="flex justify-center py-10">
              <Loader2 className="h-6 w-6 animate-spin text-rose-deep" />
            </div>
          ) : publications.length === 0 ? (
            <div className="rounded-3xl border border-dashed border-line bg-white p-8 text-center text-xs text-muted">
              Історія публікацій порожня. Оберіть інтеграції під час публікації товару або роботи.
            </div>
          ) : (
            <div className="space-y-2.5">
              {publications.map((pub) => {
                const pMeta = getProviderMeta(pub.provider);
                const badge =
                  pub.status === "published"
                    ? "bg-emerald-100 text-emerald-800"
                    : pub.status === "dry_run"
                      ? "bg-amber-100 text-amber-800"
                      : "bg-red-100 text-red-700";
                return (
                  <article
                    key={pub.id}
                    className="rounded-3xl border border-line bg-white p-3.5 shadow-sm"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-1.5">
                        <span
                          className={`rounded-full border px-2 py-0.5 text-[10px] font-bold ${pMeta.badgeClass}`}
                        >
                          {pMeta.shortLabel}
                        </span>
                        <span className="text-xs font-bold text-ink">
                          {pub.integration_name}
                        </span>
                      </div>
                      <span className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold ${badge}`}>
                        {publicationStatusLabel(pub.status)}
                      </span>
                    </div>

                    <div className="mt-1.5 text-xs font-semibold text-ink">
                      {pub.source_type === "product" ? "🎈 Товар: " : "✨ Робота: "}
                      {pub.source_title}
                    </div>
                    {pub.error_message && (
                      <p className="mt-1 text-[11px] font-medium text-red-700">
                        {pub.error_message}
                      </p>
                    )}

                    <div className="mt-2 flex flex-wrap items-center gap-2">
                      {pub.external_url && (
                        <a
                          href={pub.external_url}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex min-h-[36px] items-center gap-1 rounded-full bg-surface px-3 text-[11px] font-bold text-ink"
                        >
                          <ExternalLink className="h-3 w-3" /> Пост
                        </a>
                      )}
                      {pub.status === "failed" && pub.integration_id && (
                        <button
                          type="button"
                          disabled={retryingId === pub.id}
                          onClick={() => handleRetryPub(pub)}
                          className="inline-flex min-h-[36px] items-center gap-1 rounded-full bg-ink px-3.5 text-[11px] font-bold text-white disabled:opacity-50"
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
                  </article>
                );
              })}
            </div>
          )}
        </section>
      )}
    </div>
  );
}
