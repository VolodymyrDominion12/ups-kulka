"""Domain entities and provider rules for social integrations (specs/022-social-integrations)."""

import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum

from ups_kulka.modules.integrations.domain.errors import InvalidIntegration

MAX_NAME_LENGTH = 120
MAX_TEMPLATE_LENGTH = 2000
MAX_CONFIG_KEYS = 20
MAX_CONFIG_VALUE_LENGTH = 500
VALID_TIKTOK_PRIVACY = frozenset(
    {"PUBLIC_TO_EVERYONE", "MUTUAL_FOLLOW_FRIENDS", "FOLLOWER_OF_CREATOR", "SELF_ONLY"}
)
VALID_TIKTOK_MODES = frozenset({"DIRECT_POST", "MEDIA_UPLOAD"})


class ProviderType(StrEnum):
    INSTAGRAM = "instagram"
    FACEBOOK = "facebook"
    TIKTOK = "tiktok"
    TELEGRAM = "telegram"
    WEBHOOK = "webhook"


class PublicationSourceType(StrEnum):
    PRODUCT = "product"
    WORK = "work"


class PublicationStatus(StrEnum):
    PUBLISHED = "published"
    FAILED = "failed"
    DRY_RUN = "dry_run"


def parse_provider(raw: str) -> ProviderType:
    try:
        return ProviderType(raw.strip().lower())
    except ValueError as exc:
        allowed = ", ".join(p.value for p in ProviderType)
        raise InvalidIntegration(f"Невідомий тип інтеграції '{raw}'. Доступні: {allowed}") from exc


def validate_provider_config(provider: ProviderType, raw_config: dict[str, str]) -> dict[str, str]:
    if len(raw_config) > MAX_CONFIG_KEYS:
        raise InvalidIntegration(
            f"Занадто багато параметрів конфігурації (макс. {MAX_CONFIG_KEYS})"
        )
    cleaned: dict[str, str] = {}
    for key, value in raw_config.items():
        clean_key = key.strip()
        clean_val = value.strip()
        if not clean_key or len(clean_key) > 64:
            raise InvalidIntegration("Назва параметра конфігурації має бути від 1 до 64 символів")
        if len(clean_val) > MAX_CONFIG_VALUE_LENGTH:
            raise InvalidIntegration(
                f"Значення параметра '{clean_key}' довше за {MAX_CONFIG_VALUE_LENGTH} символів"
            )
        if clean_val:
            cleaned[clean_key] = clean_val

    if provider in {
        ProviderType.INSTAGRAM,
        ProviderType.FACEBOOK,
        ProviderType.TIKTOK,
        ProviderType.TELEGRAM,
    } and not cleaned.get("account_id"):
        raise InvalidIntegration(
            f"Для інтеграції '{provider.value}' обов'язково вкажіть account_id"
        )
    if provider == ProviderType.TIKTOK:
        privacy = cleaned.get("privacy_level", "PUBLIC_TO_EVERYONE")
        if privacy not in VALID_TIKTOK_PRIVACY:
            raise InvalidIntegration("Некоректний рівень приватності TikTok (privacy_level)")
        cleaned["privacy_level"] = privacy
        post_mode = cleaned.get("post_mode", "DIRECT_POST")
        if post_mode not in VALID_TIKTOK_MODES:
            raise InvalidIntegration("Некоректний режим публікації TikTok (post_mode)")
        cleaned["post_mode"] = post_mode
    if provider == ProviderType.WEBHOOK:
        url = cleaned.get("endpoint_url", "")
        if not (url.startswith("https://") or url.startswith("http://")):
            raise InvalidIntegration(
                "Для Webhook обов'язково вкажіть endpoint_url з http:// або https://"
            )
        method = cleaned.get("http_method", "POST").upper()
        if method not in {"POST", "PUT"}:
            raise InvalidIntegration("Webhook підтримує лише методи POST або PUT")
        cleaned["http_method"] = method
    return cleaned


@dataclass(slots=True)
class Integration:
    id: uuid.UUID
    name: str
    provider: ProviderType
    is_enabled: bool
    auto_select: bool
    dry_run: bool
    caption_template: str
    config: dict[str, str]
    has_secret: bool
    secret_hint: str
    created_at: datetime
    updated_at: datetime
    last_tested_at: datetime | None = None
    last_test_ok: bool | None = None
    last_test_message: str = ""

    @classmethod
    def create(
        cls,
        *,
        name: str,
        provider: str,
        is_enabled: bool = True,
        auto_select: bool = False,
        dry_run: bool = False,
        caption_template: str = "",
        config: dict[str, str] | None = None,
        has_secret: bool = False,
        secret_hint: str = "",
    ) -> "Integration":
        clean_name = _validate_name(name)
        clean_template = _validate_template(caption_template)
        prov = parse_provider(provider)
        clean_config = validate_provider_config(prov, config or {})
        now = datetime.now(UTC)
        return cls(
            id=uuid.uuid4(),
            name=clean_name,
            provider=prov,
            is_enabled=is_enabled,
            auto_select=auto_select,
            dry_run=dry_run,
            caption_template=clean_template,
            config=clean_config,
            has_secret=has_secret,
            secret_hint=secret_hint,
            created_at=now,
            updated_at=now,
        )

    def update(
        self,
        *,
        name: str | None = None,
        is_enabled: bool | None = None,
        auto_select: bool | None = None,
        dry_run: bool | None = None,
        caption_template: str | None = None,
        config: dict[str, str] | None = None,
        has_secret: bool | None = None,
        secret_hint: str | None = None,
    ) -> None:
        if name is not None:
            self.name = _validate_name(name)
        if caption_template is not None:
            self.caption_template = _validate_template(caption_template)
        if config is not None:
            self.config = validate_provider_config(self.provider, config)
        if is_enabled is not None:
            self.is_enabled = is_enabled
        if auto_select is not None:
            self.auto_select = auto_select
        if dry_run is not None:
            self.dry_run = dry_run
        if has_secret is not None:
            self.has_secret = has_secret
        if secret_hint is not None:
            self.secret_hint = secret_hint
        self.updated_at = datetime.now(UTC)

    def record_test(self, *, ok: bool, message: str, tested_at: datetime | None = None) -> None:
        self.last_tested_at = tested_at or datetime.now(UTC)
        self.last_test_ok = ok
        self.last_test_message = message[:500]
        self.updated_at = self.last_tested_at


@dataclass(slots=True)
class SocialPublication:
    id: uuid.UUID
    integration_id: uuid.UUID | None
    integration_name: str
    provider: ProviderType
    source_type: PublicationSourceType
    source_id: uuid.UUID
    source_title: str
    status: PublicationStatus
    caption: str
    image_urls: tuple[str, ...] = field(default_factory=tuple)
    external_id: str = ""
    external_url: str = ""
    error_message: str = ""
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    @classmethod
    def create(
        cls,
        *,
        integration: Integration,
        source_type: PublicationSourceType,
        source_id: uuid.UUID,
        source_title: str,
        status: PublicationStatus,
        caption: str,
        image_urls: tuple[str, ...],
        external_id: str = "",
        external_url: str = "",
        error_message: str = "",
    ) -> "SocialPublication":
        now = datetime.now(UTC)
        return cls(
            id=uuid.uuid4(),
            integration_id=integration.id,
            integration_name=integration.name,
            provider=integration.provider,
            source_type=source_type,
            source_id=source_id,
            source_title=source_title[:200],
            status=status,
            caption=caption,
            image_urls=image_urls,
            external_id=external_id[:255],
            external_url=external_url[:500],
            error_message=error_message,
            created_at=now,
            updated_at=now,
        )

    def apply_result(
        self,
        *,
        status: PublicationStatus,
        external_id: str = "",
        external_url: str = "",
        error_message: str = "",
    ) -> None:
        self.status = status
        self.external_id = external_id[:255]
        self.external_url = external_url[:500]
        self.error_message = error_message
        self.updated_at = datetime.now(UTC)


def _validate_name(name: str) -> str:
    clean = name.strip()
    if not clean:
        raise InvalidIntegration("Назва інтеграції не може бути порожньою")
    if len(clean) > MAX_NAME_LENGTH:
        raise InvalidIntegration(f"Назва інтеграції не може бути довшою за {MAX_NAME_LENGTH}")
    return clean


def _validate_template(template: str) -> str:
    clean = template.strip()
    if len(clean) > MAX_TEMPLATE_LENGTH:
        raise InvalidIntegration(
            f"Шаблон підпису не може бути довшим за {MAX_TEMPLATE_LENGTH} символів"
        )
    return clean
