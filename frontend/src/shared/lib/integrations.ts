/**
 * Pure client-side helpers for social integrations & cross-posting (specs/022).
 */

import type {
  IntegrationOut,
  IntegrationProvider,
  PublicationStatus,
  SocialPublicationOut,
} from "@/shared/api/admin";

export interface ProviderMeta {
  provider: IntegrationProvider;
  label: string;
  shortLabel: string;
  badgeClass: string;
  accountLabel: string;
  accountPlaceholder: string;
  secretLabel: string;
  secretPlaceholder: string;
  secretRequired: boolean;
  helpText: string;
}

export const PROVIDERS: readonly ProviderMeta[] = [
  {
    provider: "instagram",
    label: "Instagram",
    shortLabel: "Instagram",
    badgeClass: "bg-pink-100 text-pink-800 border-pink-200",
    accountLabel: "Instagram Business Account ID",
    accountPlaceholder: "17841400000000000",
    secretLabel: "Meta Access Token",
    secretPlaceholder: "EAAGm0PX4ZCpsBA...",
    secretRequired: true,
    helpText: "Публікує фото або карусель через Meta Graph API.",
  },
  {
    provider: "facebook",
    label: "Facebook",
    shortLabel: "Facebook",
    badgeClass: "bg-blue-100 text-blue-800 border-blue-200",
    accountLabel: "Facebook Page ID",
    accountPlaceholder: "102938475612345",
    secretLabel: "Page Access Token",
    secretPlaceholder: "EAAGm0PX4ZCpsBA...",
    secretRequired: true,
    helpText: "Публікує пост з фото на бізнес-сторінку Facebook.",
  },
  {
    provider: "tiktok",
    label: "TikTok",
    shortLabel: "TikTok",
    badgeClass: "bg-zinc-900 text-white border-zinc-800",
    accountLabel: "TikTok Creator ID / @handle",
    accountPlaceholder: "@ups_kulka",
    secretLabel: "TikTok OAuth Access Token",
    secretPlaceholder: "act.example...",
    secretRequired: true,
    helpText: "Публікує фото-карусель через TikTok Content Posting API (Photo Post).",
  },
  {
    provider: "telegram",
    label: "Telegram-канал",
    shortLabel: "Telegram",
    badgeClass: "bg-sky-100 text-sky-800 border-sky-200",
    accountLabel: "Канал (@username або chat_id)",
    accountPlaceholder: "@ups_kulka_kyiv",
    secretLabel: "Telegram Bot Token",
    secretPlaceholder: "123456:ABC-DEF...",
    secretRequired: true,
    helpText: "Надсилає фото або альбом у Telegram-канал від імені бота.",
  },
  {
    provider: "webhook",
    label: "Webhook / Нова інтеграція",
    shortLabel: "Webhook",
    badgeClass: "bg-violet-100 text-violet-800 border-violet-200",
    accountLabel: "URL ендпоінта (Make / n8n / Zapier / власний API)",
    accountPlaceholder: "https://hook.eu1.make.com/...",
    secretLabel: "Токен авторизації (опційно)",
    secretPlaceholder: "Bearer ... або API key",
    secretRequired: false,
    helpText: "Універсальний JSON POST/PUT запит для будь-якої нової платформи.",
  },
];

export function getProviderMeta(provider: IntegrationProvider): ProviderMeta {
  return PROVIDERS.find((p) => p.provider === provider) ?? PROVIDERS[PROVIDERS.length - 1];
}

export interface IntegrationFormInput {
  name: string;
  provider: IntegrationProvider;
  accountId: string;
  endpointUrl: string;
  secret: string;
  hasExistingSecret: boolean;
  dryRun: boolean;
}

export function validateIntegrationForm(input: IntegrationFormInput): string | null {
  if (!input.name.trim()) return "Вкажіть назву інтеграції";
  if (input.provider === "webhook") {
    const url = input.endpointUrl.trim();
    if (!url.startsWith("http://") && !url.startsWith("https://")) {
      return "Вкажіть коректний URL (починається з https:// або http://)";
    }
    return null;
  }
  if (!input.accountId.trim()) {
    return `Вкажіть ${getProviderMeta(input.provider).accountLabel}`;
  }
  if (!input.dryRun && !input.secret.trim() && !input.hasExistingSecret) {
    return "Вкажіть токен доступу або увімкніть тестовий режим (dry-run)";
  }
  return null;
}

export function defaultSelectedIntegrationIds(
  integrations: readonly IntegrationOut[],
): string[] {
  return integrations.filter((item) => item.is_enabled && item.auto_select).map((item) => item.id);
}

export function buildSocialCaptionPreview(ctx: {
  template?: string;
  isProduct: boolean;
  name: string;
  description?: string;
  priceUah?: number | null;
  url?: string;
}): string {
  const defaultTemplate = ctx.isProduct
    ? "🎈 {name}\n💰 Ціна: {price}\n\n{description}\n\nЗамовити на сайті: {url}"
    : "✨ Наша робота: {name}\n\n{description}\n\nБільше робіт на сайті: {url}";
  const raw = (ctx.template || "").trim() || defaultTemplate;
  const priceStr =
    ctx.priceUah && ctx.priceUah > 0 ? `${Math.round(ctx.priceUah)} грн` : "";
  const replaced = raw
    .replaceAll("{name}", ctx.name.trim())
    .replaceAll("{price}", priceStr)
    .replaceAll("{description}", (ctx.description || "").trim())
    .replaceAll("{url}", (ctx.url || "").trim());

  const compact: string[] = [];
  for (const line of replaced.split("\n")) {
    const trimmed = line.trimEnd();
    if (!trimmed && (compact.length === 0 || compact[compact.length - 1] === "")) {
      continue;
    }
    compact.push(trimmed);
  }
  return compact.join("\n").trim();
}

export function publicationStatusLabel(status: PublicationStatus): string {
  if (status === "published") return "Опубліковано";
  if (status === "dry_run") return "Тест (dry-run)";
  return "Помилка";
}

export function summarizePublishBatch(results: readonly SocialPublicationOut[]): {
  tone: "success" | "error";
  message: string;
} {
  if (results.length === 0) {
    return { tone: "success", message: "Соцмережі не обрано" };
  }
  const okCount = results.filter((r) => r.status === "published" || r.status === "dry_run").length;
  const failCount = results.length - okCount;
  if (failCount === 0) {
    return {
      tone: "success",
      message:
        okCount === 1
          ? `Опубліковано в ${results[0].integration_name}`
          : `Опубліковано в ${okCount} канали`,
    };
  }
  if (okCount === 0) {
    return {
      tone: "error",
      message: `Не вдалося опублікувати в соцмережі (${failCount} помилок)`,
    };
  }
  return {
    tone: "error",
    message: `Опубліковано: ${okCount}, з помилкою: ${failCount}`,
  };
}
