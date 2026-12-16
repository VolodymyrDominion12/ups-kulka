import { describe, expect, it } from "vitest";
import type { IntegrationOut, SocialPublicationOut } from "@/shared/api/admin";
import {
  buildSocialCaptionPreview,
  defaultSelectedIntegrationIds,
  publicationStatusLabel,
  summarizePublishBatch,
  validateIntegrationForm,
} from "../integrations";

const makeIntegration = (overrides: Partial<IntegrationOut> = {}): IntegrationOut => ({
  id: "i-1",
  name: "Instagram УПС",
  provider: "instagram",
  is_enabled: true,
  auto_select: true,
  dry_run: false,
  caption_template: "",
  config: { account_id: "1784" },
  has_secret: true,
  secret_hint: "••••1234",
  last_tested_at: null,
  last_test_ok: null,
  last_test_message: "",
  created_at: "2026-12-16T10:00:00Z",
  updated_at: "2026-12-16T10:00:00Z",
  ...overrides,
});

const makePub = (overrides: Partial<SocialPublicationOut> = {}): SocialPublicationOut => ({
  id: "pub-1",
  integration_id: "i-1",
  integration_name: "Instagram УПС",
  provider: "instagram",
  source_type: "product",
  source_id: "p-1",
  source_title: "Фонтан",
  status: "published",
  caption: "Текст",
  image_urls: [],
  external_id: "123",
  external_url: "",
  error_message: "",
  created_at: "2026-12-16T10:00:00Z",
  updated_at: "2026-12-16T10:00:00Z",
  ...overrides,
});

describe("integrations helpers", () => {
  it("validates provider-specific required fields", () => {
    expect(
      validateIntegrationForm({
        name: "IG",
        provider: "instagram",
        accountId: "",
        endpointUrl: "",
        secret: "tok",
        hasExistingSecret: false,
        dryRun: false,
      }),
    ).toContain("Instagram");

    expect(
      validateIntegrationForm({
        name: "IG",
        provider: "instagram",
        accountId: "1784",
        endpointUrl: "",
        secret: "",
        hasExistingSecret: false,
        dryRun: false,
      }),
    ).toContain("токен");

    expect(
      validateIntegrationForm({
        name: "IG Dry",
        provider: "instagram",
        accountId: "1784",
        endpointUrl: "",
        secret: "",
        hasExistingSecret: false,
        dryRun: true,
      }),
    ).toBeNull();

    expect(
      validateIntegrationForm({
        name: "Make",
        provider: "webhook",
        accountId: "",
        endpointUrl: "https://hook.make.com/123",
        secret: "",
        hasExistingSecret: false,
        dryRun: false,
      }),
    ).toBeNull();
  });

  it("selects only enabled auto_select integrations by default", () => {
    const list = [
      makeIntegration({ id: "1", is_enabled: true, auto_select: true }),
      makeIntegration({ id: "2", is_enabled: false, auto_select: true }),
      makeIntegration({ id: "3", is_enabled: true, auto_select: false }),
    ];
    expect(defaultSelectedIntegrationIds(list)).toEqual(["1"]);
  });

  it("renders caption preview and summarizes publish results", () => {
    const caption = buildSocialCaptionPreview({
      isProduct: true,
      name: "Рожевий фонтан",
      priceUah: 1250,
      description: "Для свята",
      url: "https://ups-kulka.ua/tovar/fontan",
    });
    expect(caption).toContain("Рожевий фонтан");
    expect(caption).toContain("1250 грн");

    expect(publicationStatusLabel("dry_run")).toBe("Тест (dry-run)");
    expect(summarizePublishBatch([makePub({ status: "published" })]).tone).toBe("success");
    expect(
      summarizePublishBatch([makePub({ status: "published" }), makePub({ status: "failed" })]).tone,
    ).toBe("error");
  });
});
