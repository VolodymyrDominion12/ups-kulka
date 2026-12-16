"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  BarChart3,
  Camera,
  Images,
  LayoutGrid,
  Loader2,
  Lock,
  LogOut,
  MoreHorizontal,
  Plug,
  ShoppingBag,
  Sparkles,
  Tags,
  X,
} from "lucide-react";
import {
  adminApi,
  getStoredAdminToken,
  IntegrationOut,
  ProductOut,
  setStoredAdminToken,
  TagOut,
} from "@/shared/api/admin";
import { QuickPublishTab } from "@/features/admin/QuickPublishTab";
import { OrdersSalonTab } from "@/features/admin/OrdersSalonTab";
import { CatalogManageTab } from "@/features/admin/CatalogManageTab";
import { AnalyticsMarketingTab } from "@/features/admin/AnalyticsMarketingTab";
import { TagSeoTab } from "@/features/admin/TagSeoTab";
import { HomeBannersTab } from "@/features/admin/HomeBannersTab";
import { WorksTab } from "@/features/admin/WorksTab";
import { IntegrationsTab } from "@/features/admin/IntegrationsTab";
import { AdminFeedbackProvider } from "@/shared/ui/AdminFeedback";

type AdminTab =
  | "orders"
  | "publish"
  | "catalog"
  | "works"
  | "integrations"
  | "analytics"
  | "tags"
  | "banners";

const SECONDARY_TABS: readonly {
  id: AdminTab;
  label: string;
  subtitle: string;
  icon: React.ComponentType<{ className?: string }>;
}[] = [
  {
    id: "integrations",
    label: "Інтеграції",
    subtitle: "TikTok, Instagram, Facebook, Telegram, Webhook",
    icon: Plug,
  },
  {
    id: "analytics",
    label: "Аналітика",
    subtitle: "Продажі, маркетинг, клієнти, свята",
    icon: BarChart3,
  },
  {
    id: "tags",
    label: "Теги й SEO",
    subtitle: "Підбірки та SEO-тексти",
    icon: Tags,
  },
  {
    id: "banners",
    label: "Банери",
    subtitle: "Слайдер і святкові банери головної",
    icon: Sparkles,
  },
];

export default function AdminMobilePage() {
  const [authenticated, setAuthenticated] = useState<boolean | null>(null);
  const [password, setPassword] = useState("");
  const [loginError, setLoginError] = useState<string | null>(null);
  const [loggingIn, setLoggingIn] = useState(false);

  const [activeTab, setActiveTab] = useState<AdminTab>("publish");
  const [moreMenuOpen, setMoreMenuOpen] = useState(false);
  const [tags, setTags] = useState<TagOut[]>([]);
  const [products, setProducts] = useState<ProductOut[]>([]);
  const [integrations, setIntegrations] = useState<IntegrationOut[]>([]);
  const [prefillFromOrder, setPrefillFromOrder] = useState<{
    name: string;
    priceUah: number;
  } | null>(null);

  const bootstrapAdminData = useCallback(async () => {
    try {
      await adminApi.me();
      setAuthenticated(true);
      const [tagList, productPage, integrationList] = await Promise.all([
        adminApi.listTags(),
        adminApi.listAdminProducts({ limit: 100 }),
        adminApi.listIntegrations().catch(() => [] as IntegrationOut[]),
      ]);
      setTags(tagList);
      setProducts(productPage.items);
      setIntegrations(integrationList);
    } catch {
      setAuthenticated(false);
    }
  }, []);

  useEffect(() => {
    const token = getStoredAdminToken();
    if (!token) {
      setAuthenticated(false);
      return;
    }
    void bootstrapAdminData();
  }, [bootstrapAdminData]);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoginError(null);
    setLoggingIn(true);
    try {
      await adminApi.login(password);
      setPassword("");
      await bootstrapAdminData();
    } catch (err) {
      setLoginError(
        err instanceof Error ? err.message : "Невірний пароль адміністратора"
      );
    } finally {
      setLoggingIn(false);
    }
  };

  const handleLogout = () => {
    setStoredAdminToken(null);
    setAuthenticated(false);
  };

  const openTab = (tab: AdminTab) => {
    setActiveTab(tab);
    setMoreMenuOpen(false);
  };

  const isSecondaryActive = SECONDARY_TABS.some((t) => t.id === activeTab);

  if (authenticated === null) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-bg">
        <Loader2 className="h-8 w-8 animate-spin text-rose-deep" />
      </div>
    );
  }

  if (!authenticated) {
    return (
      <main className="mx-auto flex min-h-screen max-w-md flex-col justify-center px-5 py-10">
        <div className="rounded-3xl border border-line bg-white p-6 shadow-card">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-accent-soft text-rose-deep">
            <Lock className="h-6 w-6" />
          </div>
          <h1 className="mt-4 text-center font-display text-2xl font-extrabold text-ink">
            УПС! Кулька · Салон
          </h1>
          <p className="mt-1 text-center text-xs text-muted">
            Мобільна адмін-панель для швидкої публікації композицій з камери та
            аналітики продажів
          </p>

          <form onSubmit={handleLogin} className="mt-6 space-y-4">
            <div>
              <label className="text-xs font-bold text-muted">
                Пароль адміністратора
              </label>
              <input
                type="password"
                required
                autoFocus
                placeholder="Введіть пароль..."
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="mt-1 min-h-[50px] w-full rounded-2xl border border-line bg-surface px-4 text-base font-bold text-ink focus:border-rose focus:outline-none"
              />
            </div>

            {loginError && (
              <div className="rounded-2xl bg-red-50 px-3.5 py-2.5 text-xs font-semibold text-red-700">
                {loginError}
              </div>
            )}

            <button
              type="submit"
              disabled={loggingIn}
              className="flex min-h-[50px] w-full items-center justify-center rounded-full bg-ink text-sm font-bold text-white shadow-pop transition active:scale-[0.99]"
            >
              {loggingIn ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                "Увійти в адмін-панель"
              )}
            </button>
          </form>
        </div>
      </main>
    );
  }

  return (
    <AdminFeedbackProvider
      toastOffsetClass={
        activeTab === "publish" ? "bottom-[152px]" : "bottom-[76px]"
      }
    >
      <div className="mx-auto min-h-screen max-w-xl bg-bg">
        {/* Compact Sticky Salon Header */}
        <header className="sticky top-0 z-30 flex items-center justify-between border-b border-line bg-bg/90 px-4 py-3 backdrop-blur">
          <div className="flex items-center gap-2">
            <span className="flex h-8 w-8 items-center justify-center rounded-full bg-rose-deep text-sm text-white">
              🎈
            </span>
            <div>
              <h1 className="font-display text-sm font-extrabold leading-tight text-ink">
                УПС! Кулька · Салон
              </h1>
              <p className="text-[11px] text-muted">
                {activeTab === "publish" && "Експрес-публікація з камери"}
                {activeTab === "orders" && "Дошка замовлень салону"}
                {activeTab === "catalog" && `Каталог (${products.length})`}
                {activeTab === "works" && "Наші роботи (портфоліо)"}
                {activeTab === "integrations" &&
                  `Інтеграції (${integrations.filter((i) => i.is_enabled).length} акт.)`}
                {activeTab === "analytics" && "Аналітика та маркетинг"}
                {activeTab === "tags" && "SEO підбірки"}
                {activeTab === "banners" && "Слайдер і святкові банери головної"}
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={handleLogout}
            title="Вийти"
            className="inline-flex h-10 w-10 items-center justify-center rounded-full border border-line bg-white text-muted hover:text-ink"
          >
            <LogOut className="h-4 w-4" />
          </button>
        </header>

        {/* Main Content Area */}
        <main className="px-4 pt-4">
          {activeTab === "publish" && (
            <QuickPublishTab
              tags={tags}
              integrations={integrations}
              prefillName={prefillFromOrder?.name}
              prefillPriceUah={prefillFromOrder?.priceUah}
              onPublished={(created) => {
                setProducts((prev) => [created, ...prev]);
                setPrefillFromOrder(null);
              }}
              onTagsChanged={() => {
                void adminApi.listTags().then(setTags);
              }}
              onOpenIntegrations={() => openTab("integrations")}
            />
          )}

          {activeTab === "orders" && (
            <OrdersSalonTab
              products={products}
              onShootFromOrder={(prefill) => {
                setPrefillFromOrder(prefill);
                openTab("publish");
              }}
            />
          )}

          {activeTab === "catalog" && (
            <CatalogManageTab
              products={products}
              tags={tags}
              integrations={integrations}
              onProductUpdated={(updated) =>
                setProducts((prev) =>
                  prev.map((p) => (p.id === updated.id ? updated : p))
                )
              }
              onOpenIntegrations={() => openTab("integrations")}
            />
          )}

          {activeTab === "works" && (
            <WorksTab
              products={products}
              integrations={integrations}
              onOpenIntegrations={() => openTab("integrations")}
            />
          )}

          {activeTab === "integrations" && (
            <IntegrationsTab
              integrations={integrations}
              onIntegrationsChanged={setIntegrations}
            />
          )}

          {activeTab === "analytics" && <AnalyticsMarketingTab />}

          {activeTab === "tags" && <TagSeoTab />}

          {activeTab === "banners" && <HomeBannersTab />}
        </main>

        {/* Secondary Sections Sheet (360px friendly tap targets) */}
        {moreMenuOpen && (
          <div
            role="dialog"
            aria-modal="true"
            aria-label="Додаткові розділи адмінки"
            className="fixed inset-0 z-50 flex items-end justify-center bg-ink/50 backdrop-blur-xs"
            onClick={() => setMoreMenuOpen(false)}
          >
            <div
              className="w-full max-w-xl rounded-t-3xl bg-white p-4 pb-8 shadow-2xl"
              onClick={(e) => e.stopPropagation()}
            >
              <div className="mb-3 flex items-center justify-between">
                <h2 className="font-display text-base font-extrabold text-ink">
                  Інші розділи
                </h2>
                <button
                  type="button"
                  aria-label="Закрити меню"
                  onClick={() => setMoreMenuOpen(false)}
                  className="inline-flex h-10 w-10 items-center justify-center rounded-full border border-line bg-surface text-muted"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>
              <div className="grid gap-2">
                {SECONDARY_TABS.map((item) => {
                  const Icon = item.icon;
                  const active = activeTab === item.id;
                  return (
                    <button
                      key={item.id}
                      type="button"
                      onClick={() => openTab(item.id)}
                      className={`flex min-h-[56px] w-full items-center gap-3 rounded-2xl border px-3.5 py-2.5 text-left transition ${
                        active
                          ? "border-rose-deep bg-accent-soft/70 text-rose-deep"
                          : "border-line bg-surface text-ink"
                      }`}
                    >
                      <span
                        className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl ${
                          active
                            ? "bg-rose-deep text-white"
                            : "bg-white text-rose-deep"
                        }`}
                      >
                        <Icon className="h-5 w-5" />
                      </span>
                      <span className="min-w-0 flex-1">
                        <span className="block text-sm font-bold leading-tight">
                          {item.label}
                        </span>
                        <span className="block truncate text-[11px] text-muted">
                          {item.subtitle}
                        </span>
                      </span>
                    </button>
                  );
                })}
              </div>
            </div>
          </div>
        )}

        {/* Sticky Bottom Thumb Navigation Bar (5 large ergonomic buttons for 360px) */}
        <nav className="fixed bottom-0 left-0 right-0 z-40 mx-auto max-w-xl border-t border-line bg-white/95 px-2 py-1.5 backdrop-blur">
          <div className="grid grid-cols-5 gap-1">
            <button
              type="button"
              onClick={() => openTab("orders")}
              className={`flex min-h-[48px] flex-col items-center justify-center rounded-2xl text-[11px] font-bold transition ${
                activeTab === "orders"
                  ? "bg-accent-soft/70 text-rose-deep"
                  : "text-muted"
              }`}
            >
              <ShoppingBag className="h-4 w-4" />
              <span className="mt-0.5">Замовлення</span>
            </button>

            <button
              type="button"
              onClick={() => openTab("publish")}
              className={`flex min-h-[48px] flex-col items-center justify-center rounded-2xl text-[11px] font-bold transition ${
                activeTab === "publish"
                  ? "bg-rose-deep text-white shadow-sm"
                  : "text-ink"
              }`}
            >
              <Camera className="h-4 w-4" />
              <span className="mt-0.5">+ Фото</span>
            </button>

            <button
              type="button"
              onClick={() => openTab("catalog")}
              className={`flex min-h-[48px] flex-col items-center justify-center rounded-2xl text-[11px] font-bold transition ${
                activeTab === "catalog"
                  ? "bg-accent-soft/70 text-rose-deep"
                  : "text-muted"
              }`}
            >
              <LayoutGrid className="h-4 w-4" />
              <span className="mt-0.5">Каталог</span>
            </button>

            <button
              type="button"
              onClick={() => openTab("works")}
              className={`flex min-h-[48px] flex-col items-center justify-center rounded-2xl text-[11px] font-bold transition ${
                activeTab === "works"
                  ? "bg-accent-soft/70 text-rose-deep"
                  : "text-muted"
              }`}
            >
              <Images className="h-4 w-4" />
              <span className="mt-0.5">Роботи</span>
            </button>

            <button
              type="button"
              onClick={() => setMoreMenuOpen((v) => !v)}
              className={`flex min-h-[48px] flex-col items-center justify-center rounded-2xl text-[11px] font-bold transition ${
                isSecondaryActive || moreMenuOpen
                  ? "bg-accent-soft/70 text-rose-deep"
                  : "text-muted"
              }`}
            >
              <MoreHorizontal className="h-4 w-4" />
              <span className="mt-0.5">Ще</span>
            </button>
          </div>
        </nav>
      </div>
    </AdminFeedbackProvider>
  );
}
