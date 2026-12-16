/**
 * Typed API client for the UPS! Kulka mobile admin panel and storefront.
 * Mirrors contracts/openapi.json.
 */

export interface TagOut {
  id: string;
  group: string;
  slug: string;
  name: string;
}

export interface TagSummaryOut extends TagOut {
  product_count: number;
  is_indexable: boolean;
}

export interface FaqItemOut {
  question: string;
  answer: string;
}

export interface TagDetailOut extends TagSummaryOut {
  seo_title: string;
  seo_description: string;
  intro_text: string;
  seo_text: string;
  faq: FaqItemOut[];
}

export interface ProductImageOut {
  media_id: string;
  position: number;
  url_prefix: string;
  blur_data_url: string;
  width: number;
  height: number;
  variants: Record<string, string>;
}

export interface ProductOut {
  id: string;
  slug: string;
  name: string;
  description: string;
  price_kopecks: number;
  old_price_kopecks?: number | null;
  is_active: boolean;
  created_at: string;
  tags: TagOut[];
  images: ProductImageOut[];
}

export interface ProductPageOut {
  items: ProductOut[];
  total: number;
  limit: number;
  offset: number;
}

export interface WorkProductRefOut {
  id: string;
  slug: string;
  name: string;
  price_kopecks: number;
  is_active: boolean;
  cover_image: ProductImageOut | null;
}

export interface WorkOut {
  id: string;
  slug: string;
  title: string;
  description: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  images: ProductImageOut[];
  products: WorkProductRefOut[];
}

export interface WorkPageOut {
  items: WorkOut[];
  total: number;
  limit: number;
  offset: number;
}

export interface CreateWorkInput {
  title: string;
  description?: string;
  slug?: string | null;
  is_active?: boolean;
  media_ids: string[];
  product_ids?: string[];
}

export interface UpdateWorkInput {
  title?: string;
  description?: string;
  is_active?: boolean;
  media_ids?: string[];
  product_ids?: string[];
}

export type IntegrationProvider =
  | "instagram"
  | "facebook"
  | "tiktok"
  | "telegram"
  | "webhook";

export type PublicationSourceType = "product" | "work";
export type PublicationStatus = "published" | "failed" | "dry_run";

export interface IntegrationOut {
  id: string;
  name: string;
  provider: IntegrationProvider;
  is_enabled: boolean;
  auto_select: boolean;
  dry_run: boolean;
  caption_template: string;
  config: Record<string, string>;
  has_secret: boolean;
  secret_hint: string;
  last_tested_at: string | null;
  last_test_ok: boolean | null;
  last_test_message: string;
  created_at: string;
  updated_at: string;
}

export interface CreateIntegrationInput {
  name: string;
  provider: IntegrationProvider;
  is_enabled?: boolean;
  auto_select?: boolean;
  dry_run?: boolean;
  caption_template?: string;
  config: Record<string, string>;
  secret?: string | null;
}

export interface UpdateIntegrationInput {
  name?: string;
  is_enabled?: boolean;
  auto_select?: boolean;
  dry_run?: boolean;
  caption_template?: string;
  config?: Record<string, string>;
  secret?: string | null;
  clear_secret?: boolean;
}

export interface IntegrationTestOut {
  integration_id: string;
  ok: boolean;
  message: string;
  checked_at: string;
}

export interface SocialPublicationOut {
  id: string;
  integration_id: string | null;
  integration_name: string;
  provider: IntegrationProvider;
  source_type: PublicationSourceType;
  source_id: string;
  source_title: string;
  status: PublicationStatus;
  caption: string;
  image_urls: string[];
  external_id: string;
  external_url: string;
  error_message: string;
  created_at: string;
  updated_at: string;
}

export interface SocialPublicationPageOut {
  items: SocialPublicationOut[];
  total: number;
  limit: number;
  offset: number;
}

export interface SocialPublishBatchOut {
  results: SocialPublicationOut[];
}

export interface MediaAssetOut {
  id: string;
  original_filename: string;
  mime_type: string;
  file_size_bytes: number;
  width: number;
  height: number;
  url_prefix: string;
  blur_data_url: string;
  variants: Record<string, string>;
  created_at: string;
}

export type BannerLayout = "balloons" | "image" | "split" | "collection";
export type BannerTheme = "rose" | "red" | "gold" | "dark";
export type BannerState = "draft" | "scheduled" | "active" | "expired";

export interface BannerImageOut {
  url_prefix: string;
  blur_data_url: string;
  width: number;
  height: number;
  variants: Record<string, string>;
}

export interface AdminBannerOut {
  id: string;
  name: string;
  layout: BannerLayout;
  status: "draft" | "published";
  state: BannerState;
  pinned: boolean;
  starts_at: string;
  ends_at: string;
  priority: number;
  headline: string;
  subtitle: string;
  cta_label: string;
  cta_url: string;
  cta2_label: string;
  cta2_url: string;
  media_id: string | null;
  media_mobile_id: string | null;
  image: BannerImageOut | null;
  image_mobile: BannerImageOut | null;
  image_alt: string;
  theme: BannerTheme;
  tag_slug: string | null;
  ribbon_text: string;
  ribbon_url: string;
  created_at: string;
  updated_at: string;
}

export type SlideTone = "blush" | "lavender" | "peach" | "sky" | "cream";

export interface AdminSlideOut {
  id: string;
  eyebrow: string;
  headline: string;
  subtitle: string;
  cta_label: string;
  cta_url: string;
  media_id: string;
  media_mobile_id: string | null;
  image: BannerImageOut | null;
  image_mobile: BannerImageOut | null;
  image_alt: string;
  tone: SlideTone;
  position: number;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface AdminSlidePageOut {
  items: AdminSlideOut[];
  total: number;
  limit: number;
  offset: number;
}

export interface SlidePayload {
  eyebrow: string;
  headline: string;
  subtitle: string;
  cta_label: string;
  cta_url: string;
  media_id: string;
  media_mobile_id: string | null;
  image_alt: string;
  tone: SlideTone;
  is_active: boolean;
}

export interface AdminBannerPageOut {
  items: AdminBannerOut[];
  total: number;
  limit: number;
  offset: number;
}

/** A ready holiday campaign: POST it back as a payload to create a real (draft) campaign. */
export interface BannerPresetOut {
  key: string;
  title: string;
  description: string;
  name: string;
  layout: BannerLayout;
  theme: BannerTheme;
  headline: string;
  subtitle: string;
  starts_at: string;
  ends_at: string;
  priority: number;
  cta_label: string;
  cta_url: string;
  cta2_label: string;
  cta2_url: string;
  ribbon_text: string;
  ribbon_url: string;
}

/** Body of POST/PATCH /api/v1/admin/banners (dates are ISO strings with an offset). */
export interface BannerPayload {
  name: string;
  layout: BannerLayout;
  starts_at: string;
  ends_at: string;
  headline: string;
  subtitle: string;
  priority: number;
  cta_label: string;
  cta_url: string;
  cta2_label: string;
  cta2_url: string;
  media_id: string | null;
  media_mobile_id: string | null;
  image_alt: string;
  theme: BannerTheme;
  tag_slug: string | null;
  ribbon_text: string;
  ribbon_url: string;
}

export type OrderStatus =
  | "new"
  | "confirmed"
  | "assembled"
  | "shipped"
  | "completed"
  | "cancelled";

export type OrderSource =
  | "storefront"
  | "instagram"
  | "telegram"
  | "phone"
  | "walk_in";

export interface PlacedOrderItemOut {
  product_id: string;
  product_name: string;
  unit_price_kopecks: number;
  quantity: number;
  total_kopecks: number;
}

export interface OrderStatusEntryOut {
  id: string;
  from_status: string | null;
  to_status: string;
  note: string;
  changed_at: string;
}

export interface AdminOrderOut {
  id: string;
  number: number;
  status: OrderStatus;
  customer_name: string;
  customer_phone: string;
  comment: string;
  delivery_method: "pickup" | "taxi";
  delivery_address: string | null;
  delivery_date: string | null;
  delivery_slot: string | null;
  payment_method: "on_delivery" | "online";
  subtotal_kopecks: number;
  discount_kopecks: number;
  total_kopecks: number;
  order_source: OrderSource;
  utm_source: string | null;
  utm_medium: string | null;
  utm_campaign: string | null;
  landing_page: string | null;
  promo_code: string | null;
  internal_note: string;
  created_at: string;
  updated_at: string;
  items: PlacedOrderItemOut[];
  status_history: OrderStatusEntryOut[];
}

export interface AdminOrderPageOut {
  items: AdminOrderOut[];
  total: number;
  limit: number;
  offset: number;
}

export interface SalesKpiOut {
  revenue_kopecks: number;
  previous_revenue_kopecks: number;
  revenue_change_percent: number | null;
  orders_count: number;
  previous_orders_count: number;
  orders_change_percent: number | null;
  cancelled_orders_count: number;
  avg_order_value_kopecks: number;
  previous_avg_order_value_kopecks: number;
  avg_order_change_percent: number | null;
  units_sold: number;
  unique_customers_count: number;
  repeat_customers_count: number;
  repeat_customers_rate_percent: number;
}

export interface DailySalesPointOut {
  date: string;
  revenue_kopecks: number;
  orders_count: number;
}

export interface BreakdownItemOut {
  key: string;
  label: string;
  orders_count: number;
  revenue_kopecks: number;
  share_percent: number;
}

export interface PromoPerformanceOut {
  promo_code: string;
  orders_count: number;
  revenue_kopecks: number;
  discount_kopecks: number;
}

export interface ProductPerformanceOut {
  product_id: string;
  product_name: string;
  slug: string | null;
  units_sold: number;
  orders_count: number;
  revenue_kopecks: number;
}

export interface TagGroupPerformanceOut {
  group: string;
  tag_slug: string;
  tag_name: string;
  units_sold: number;
  revenue_kopecks: number;
}

export interface HourlyBucketOut {
  day_of_week: number;
  hour: number;
  orders_count: number;
}

export interface AnalyticsDashboardOut {
  date_from: string;
  date_to: string;
  kpi: SalesKpiOut;
  daily_series: DailySalesPointOut[];
  by_status: BreakdownItemOut[];
  by_delivery_method: BreakdownItemOut[];
  by_payment_method: BreakdownItemOut[];
  by_order_source: BreakdownItemOut[];
  by_utm_source: BreakdownItemOut[];
  by_utm_campaign: BreakdownItemOut[];
  by_landing_page: BreakdownItemOut[];
  promo_codes: PromoPerformanceOut[];
  top_products: ProductPerformanceOut[];
  zero_sales_products: ProductPerformanceOut[];
  by_tag_group: TagGroupPerformanceOut[];
  hourly_heatmap: HourlyBucketOut[];
}

export interface CustomerCrmOut {
  phone: string;
  name: string;
  orders_count: number;
  ltv_kopecks: number;
  avg_order_value_kopecks: number;
  first_order_at: string;
  last_order_at: string;
  days_since_last_order: number;
  segment: "vip" | "repeat" | "new" | "sleeping";
  favorite_items: string[];
}

export interface CustomerCrmPageOut {
  items: CustomerCrmOut[];
  total: number;
  limit: number;
  offset: number;
}

export interface OrderAnniversaryOut {
  order_number: number;
  customer_name: string;
  customer_phone: string;
  original_date: string;
  anniversary_date: string;
  days_until: number;
  years_ago: number;
  total_kopecks: number;
  items_summary: string;
}

/** Customer holiday calendar (specs/019-customer-holidays). */
export type CustomerEventType =
  | "birthday_child"
  | "birthday_adult"
  | "holiday"
  | "other";
export type CustomerEventStatus = "new" | "contacted" | "ordered" | "skipped";
export type ReminderDays = 3 | 7 | 14 | 30;

export interface CustomerEventOut {
  id: string;
  customer_name: string;
  customer_phone: string;
  event_type: CustomerEventType;
  title: string;
  event_date: string;
  repeats_yearly: boolean;
  reminder_days: number;
  note: string;
  consent_confirmed_at: string | null;
  source_order_id: string | null;
  source_order_number: number | null;
  source_order_total_kopecks: number | null;
  source_items_summary: string;
  next_occurrence: string | null;
  days_until: number | null;
  is_due: boolean;
  status: CustomerEventStatus;
  last_action_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface CustomerEventPageOut {
  items: CustomerEventOut[];
  total: number;
  limit: number;
  offset: number;
}

export interface CreateCustomerEventInput {
  customer_name: string;
  customer_phone: string;
  event_type: CustomerEventType;
  title: string;
  event_date: string;
  repeats_yearly?: boolean;
  reminder_days?: ReminderDays;
  note?: string;
  consent_confirmed?: boolean;
  source_order_id?: string | null;
  source_order_number?: number | null;
  source_order_total_kopecks?: number | null;
  source_items_summary?: string;
}

export interface UpdateCustomerEventInput {
  customer_name?: string;
  customer_phone?: string;
  event_type?: CustomerEventType;
  title?: string;
  event_date?: string;
  repeats_yearly?: boolean;
  reminder_days?: ReminderDays;
  note?: string;
  consent_confirmed?: boolean;
}

const TOKEN_STORAGE_KEY = "ups_kulka_admin_token";

export function getStoredAdminToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_STORAGE_KEY);
}

export function setStoredAdminToken(token: string | null): void {
  if (typeof window === "undefined") return;
  if (token) {
    window.localStorage.setItem(TOKEN_STORAGE_KEY, token);
  } else {
    window.localStorage.removeItem(TOKEN_STORAGE_KEY);
  }
}

export function formatMoneyUah(kopecks: number): string {
  const hryvnias = Math.round(kopecks / 100);
  return `${hryvnias.toLocaleString("uk-UA")} ₴`;
}

async function apiRequest<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const token = getStoredAdminToken();
  const headers = new Headers(options.headers || {});
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (
    options.body &&
    !(options.body instanceof FormData) &&
    !headers.has("Content-Type")
  ) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(path, {
    ...options,
    headers,
  });

  if (response.status === 401) {
    setStoredAdminToken(null);
    throw new Error("UNAUTHORIZED");
  }

  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(body?.message || `Помилка запиту (${response.status})`);
  }

  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

export const adminApi = {
  login: async (password: string) => {
    const res = await apiRequest<{
      role: string;
      token: string;
      expires_at: string;
    }>("/api/v1/admin/auth/login", {
      method: "POST",
      body: JSON.stringify({ password }),
    });
    setStoredAdminToken(res.token);
    return res;
  },

  me: () =>
    apiRequest<{ role: string; token: string; expires_at: string }>(
      "/api/v1/admin/auth/me"
    ),

  uploadMedia: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return apiRequest<MediaAssetOut>("/api/v1/admin/media", {
      method: "POST",
      body: form,
    });
  },

  listBanners: (limit = 100) =>
    apiRequest<AdminBannerPageOut>(`/api/v1/admin/banners?limit=${limit}`),

  createBanner: (payload: BannerPayload) =>
    apiRequest<AdminBannerOut>("/api/v1/admin/banners", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  updateBanner: (id: string, payload: BannerPayload) =>
    apiRequest<AdminBannerOut>(`/api/v1/admin/banners/${id}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  listBannerPresets: () => apiRequest<BannerPresetOut[]>("/api/v1/admin/banners/presets"),

  publishBanner: (id: string) =>
    apiRequest<AdminBannerOut>(`/api/v1/admin/banners/${id}/publish`, { method: "POST" }),

  activateBanner: (id: string) =>
    apiRequest<AdminBannerOut>(`/api/v1/admin/banners/${id}/activate`, { method: "POST" }),

  deactivateBanner: (id: string) =>
    apiRequest<AdminBannerOut>(`/api/v1/admin/banners/${id}/deactivate`, { method: "POST" }),

  unpublishBanner: (id: string) =>
    apiRequest<AdminBannerOut>(`/api/v1/admin/banners/${id}/unpublish`, { method: "POST" }),

  duplicateBanner: (id: string) =>
    apiRequest<AdminBannerOut>(`/api/v1/admin/banners/${id}/duplicate`, { method: "POST" }),

  deleteBanner: (id: string) =>
    apiRequest<void>(`/api/v1/admin/banners/${id}`, { method: "DELETE" }),

  // Home slider (specs/018-home-slider)
  listSlides: (limit = 100) =>
    apiRequest<AdminSlidePageOut>(`/api/v1/admin/slides?limit=${limit}`),

  createSlide: (payload: SlidePayload) =>
    apiRequest<AdminSlideOut>("/api/v1/admin/slides", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  updateSlide: (id: string, payload: Partial<SlidePayload>) =>
    apiRequest<AdminSlideOut>(`/api/v1/admin/slides/${id}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  reorderSlides: (ids: string[]) =>
    apiRequest<AdminSlideOut[]>("/api/v1/admin/slides/reorder", {
      method: "POST",
      body: JSON.stringify({ ids }),
    }),

  deleteSlide: (id: string) =>
    apiRequest<void>(`/api/v1/admin/slides/${id}`, { method: "DELETE" }),

  listTags: () => apiRequest<TagSummaryOut[]>("/api/v1/catalog/tags"),

  getTagSeo: (slug: string) =>
    apiRequest<TagDetailOut>(`/api/v1/catalog/tags/${encodeURIComponent(slug)}`),

  updateTagSeo: (
    tagId: string,
    payload: {
      seo_title?: string;
      seo_description?: string;
      intro_text?: string;
      seo_text?: string;
      faq?: { question: string; answer: string }[];
    }
  ) =>
    apiRequest<TagDetailOut>(`/api/v1/admin/catalog/tags/${tagId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  createTag: (payload: {
    group: string;
    slug: string;
    name: string;
  }) =>
    apiRequest<TagOut>("/api/v1/catalog/tags", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  quickCreateProduct: (payload: {
    name: string;
    price_kopecks: number;
    old_price_kopecks?: number | null;
    description?: string;
    is_active?: boolean;
    tag_slugs: string[];
    media_ids: string[];
  }) =>
    apiRequest<ProductOut>("/api/v1/admin/catalog/products", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  updateProduct: (
    productId: string,
    payload: {
      name?: string;
      description?: string;
      price_kopecks?: number;
      old_price_kopecks?: number | null;
      clear_old_price?: boolean;
      is_active?: boolean;
      tag_slugs?: string[];
      media_ids?: string[];
    }
  ) =>
    apiRequest<ProductOut>(`/api/v1/admin/catalog/products/${productId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  listAdminProducts: (params: {
    q?: string;
    tag?: string;
    is_active?: boolean;
    limit?: number;
    offset?: number;
  } = {}) => {
    const search = new URLSearchParams();
    if (params.q) search.set("q", params.q);
    if (params.tag) search.set("tag", params.tag);
    if (params.is_active !== undefined)
      search.set("is_active", String(params.is_active));
    if (params.limit) search.set("limit", String(params.limit));
    if (params.offset) search.set("offset", String(params.offset));
    const qs = search.toString();
    return apiRequest<ProductPageOut>(
      `/api/v1/admin/catalog/products${qs ? `?${qs}` : ""}`
    );
  },

  listAdminOrders: (params: {
    status?: string;
    delivery_date?: string;
    delivery_method?: string;
    order_source?: string;
    q?: string;
    limit?: number;
  } = {}) => {
    const search = new URLSearchParams();
    if (params.status) search.set("status", params.status);
    if (params.delivery_date) search.set("delivery_date", params.delivery_date);
    if (params.delivery_method)
      search.set("delivery_method", params.delivery_method);
    if (params.order_source) search.set("order_source", params.order_source);
    if (params.q) search.set("q", params.q);
    if (params.limit) search.set("limit", String(params.limit));
    const qs = search.toString();
    return apiRequest<AdminOrderPageOut>(
      `/api/v1/admin/orders${qs ? `?${qs}` : ""}`
    );
  },

  updateAdminOrder: (
    number: number,
    payload: {
      status?: OrderStatus;
      status_note?: string;
      internal_note?: string;
      delivery_date?: string | null;
      time_slot?: string | null;
      address?: string | null;
    }
  ) =>
    apiRequest<AdminOrderOut>(`/api/v1/admin/orders/${number}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  createAdminOrder: (payload: {
    customer: { name: string; phone: string; comment?: string };
    delivery: {
      method: "pickup" | "taxi";
      address?: string;
      date?: string;
      time_slot?: string;
    };
    payment_method: "on_delivery" | "online";
    order_source: OrderSource;
    items: { product_id: string; quantity: number }[];
    promo_code?: string;
    discount_kopecks?: number;
    internal_note?: string;
  }) =>
    apiRequest<AdminOrderOut>("/api/v1/admin/orders", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getAnalyticsDashboard: (params: {
    date_from?: string;
    date_to?: string;
  } = {}) => {
    const search = new URLSearchParams();
    if (params.date_from) search.set("date_from", params.date_from);
    if (params.date_to) search.set("date_to", params.date_to);
    const qs = search.toString();
    return apiRequest<AnalyticsDashboardOut>(
      `/api/v1/admin/analytics/dashboard${qs ? `?${qs}` : ""}`
    );
  },

  listCustomersCrm: (params: { q?: string; segment?: string } = {}) => {
    const search = new URLSearchParams();
    if (params.q) search.set("q", params.q);
    if (params.segment) search.set("segment", params.segment);
    const qs = search.toString();
    return apiRequest<CustomerCrmPageOut>(
      `/api/v1/admin/analytics/customers${qs ? `?${qs}` : ""}`
    );
  },

  getAnniversaries: (daysAhead = 14) =>
    apiRequest<OrderAnniversaryOut[]>(
      `/api/v1/admin/analytics/anniversaries?days_ahead=${daysAhead}`
    ),

  listCustomerEvents: (
    params: {
      q?: string;
      type?: CustomerEventType;
      month?: number;
      source_order_id?: string;
      limit?: number;
      offset?: number;
    } = {}
  ) => {
    const search = new URLSearchParams();
    if (params.q) search.set("q", params.q);
    if (params.type) search.set("type", params.type);
    if (params.month) search.set("month", String(params.month));
    if (params.source_order_id)
      search.set("source_order_id", params.source_order_id);
    if (params.limit) search.set("limit", String(params.limit));
    if (params.offset) search.set("offset", String(params.offset));
    const qs = search.toString();
    return apiRequest<CustomerEventPageOut>(
      `/api/v1/admin/customer-events${qs ? `?${qs}` : ""}`
    );
  },

  listUpcomingCustomerEvents: (days = 30) =>
    apiRequest<CustomerEventOut[]>(
      `/api/v1/admin/customer-events/upcoming?days=${days}`
    ),

  createCustomerEvent: (payload: CreateCustomerEventInput) =>
    apiRequest<CustomerEventOut>("/api/v1/admin/customer-events", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  updateCustomerEvent: (eventId: string, payload: UpdateCustomerEventInput) =>
    apiRequest<CustomerEventOut>(`/api/v1/admin/customer-events/${eventId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  deleteCustomerEvent: (eventId: string) =>
    apiRequest<void>(`/api/v1/admin/customer-events/${eventId}`, {
      method: "DELETE",
    }),

  recordCustomerEventAction: (eventId: string, action: CustomerEventStatus) =>
    apiRequest<CustomerEventOut>(
      `/api/v1/admin/customer-events/${eventId}/action`,
      { method: "POST", body: JSON.stringify({ action }) }
    ),

  // --- Our Works (specs/021-our-works) ---
  listAdminWorks: (
    params: {
      q?: string;
      is_active?: boolean;
      product_id?: string;
      limit?: number;
      offset?: number;
    } = {}
  ) => {
    const search = new URLSearchParams();
    if (params.q) search.set("q", params.q);
    if (params.is_active !== undefined) search.set("is_active", String(params.is_active));
    if (params.product_id) search.set("product_id", params.product_id);
    if (params.limit) search.set("limit", String(params.limit));
    if (params.offset) search.set("offset", String(params.offset));
    const qs = search.toString();
    return apiRequest<WorkPageOut>(`/api/v1/admin/works${qs ? `?${qs}` : ""}`);
  },

  createWork: (payload: CreateWorkInput) =>
    apiRequest<WorkOut>("/api/v1/admin/works", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  updateWork: (workId: string, payload: UpdateWorkInput) =>
    apiRequest<WorkOut>(`/api/v1/admin/works/${workId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  deleteWork: (workId: string) =>
    apiRequest<void>(`/api/v1/admin/works/${workId}`, {
      method: "DELETE",
    }),

  // --- Social Integrations & Publishing (specs/022-social-integrations) ---
  listIntegrations: (
    params: { is_enabled?: boolean; provider?: IntegrationProvider } = {}
  ) => {
    const search = new URLSearchParams();
    if (params.is_enabled !== undefined) search.set("is_enabled", String(params.is_enabled));
    if (params.provider) search.set("provider", params.provider);
    const qs = search.toString();
    return apiRequest<IntegrationOut[]>(`/api/v1/admin/integrations${qs ? `?${qs}` : ""}`);
  },

  createIntegration: (payload: CreateIntegrationInput) =>
    apiRequest<IntegrationOut>("/api/v1/admin/integrations", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  updateIntegration: (integrationId: string, payload: UpdateIntegrationInput) =>
    apiRequest<IntegrationOut>(`/api/v1/admin/integrations/${integrationId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  deleteIntegration: (integrationId: string) =>
    apiRequest<void>(`/api/v1/admin/integrations/${integrationId}`, {
      method: "DELETE",
    }),

  testIntegration: (integrationId: string) =>
    apiRequest<IntegrationTestOut>(`/api/v1/admin/integrations/${integrationId}/test`, {
      method: "POST",
    }),

  publishToSocials: (payload: {
    source_type: PublicationSourceType;
    source_id: string;
    integration_ids: string[];
    caption_override?: string | null;
  }) =>
    apiRequest<SocialPublishBatchOut>("/api/v1/admin/social-publications", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  listSocialPublications: (
    params: {
      source_type?: PublicationSourceType;
      source_id?: string;
      integration_id?: string;
      status?: PublicationStatus;
      limit?: number;
      offset?: number;
    } = {}
  ) => {
    const search = new URLSearchParams();
    if (params.source_type) search.set("source_type", params.source_type);
    if (params.source_id) search.set("source_id", params.source_id);
    if (params.integration_id) search.set("integration_id", params.integration_id);
    if (params.status) search.set("status", params.status);
    if (params.limit) search.set("limit", String(params.limit));
    if (params.offset) search.set("offset", String(params.offset));
    const qs = search.toString();
    return apiRequest<SocialPublicationPageOut>(
      `/api/v1/admin/social-publications${qs ? `?${qs}` : ""}`
    );
  },

  retrySocialPublication: (publicationId: string) =>
    apiRequest<SocialPublicationOut>(
      `/api/v1/admin/social-publications/${publicationId}/retry`,
      { method: "POST" }
    ),
};
