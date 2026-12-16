"""ORM tables of the integrations module (specs/022-social-integrations/plan.md).

Rules (AGENTS.md §5):
- every foreign key has an index;
- secrets are stored ONLY encrypted (ADR 0005).
"""

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from ups_kulka.shared.infrastructure.db import Base

_PROVIDERS_SQL = "provider IN ('instagram', 'facebook', 'tiktok', 'telegram', 'webhook')"


class IntegrationRow(Base):
    __tablename__ = "integrations_channels"
    __table_args__ = (
        CheckConstraint(_PROVIDERS_SQL, name="provider_valid"),
        Index("ix_integrations_channels_enabled_created", "is_enabled", "created_at", "id"),
        Index("ix_integrations_channels_provider", "provider"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    provider: Mapped[str] = mapped_column(String(32))
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    auto_select: Mapped[bool] = mapped_column(Boolean, default=False)
    dry_run: Mapped[bool] = mapped_column(Boolean, default=False)
    caption_template: Mapped[str] = mapped_column(Text, default="")
    config: Mapped[dict[str, str]] = mapped_column(JSONB, default=dict)
    encrypted_secret: Mapped[str | None] = mapped_column(Text, nullable=True)
    secret_hint: Mapped[str] = mapped_column(String(32), default="")
    last_tested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_test_ok: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    last_test_message: Mapped[str] = mapped_column(String(500), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class SocialPublicationRow(Base):
    __tablename__ = "integrations_publications"
    __table_args__ = (
        CheckConstraint(_PROVIDERS_SQL, name="pub_provider_valid"),
        CheckConstraint("source_type IN ('product', 'work')", name="pub_source_type_valid"),
        CheckConstraint("status IN ('published', 'failed', 'dry_run')", name="pub_status_valid"),
        Index("ix_integrations_publications_integration_id", "integration_id"),
        Index("ix_integrations_publications_source", "source_type", "source_id", "created_at"),
        Index("ix_integrations_publications_created", "created_at", "id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    integration_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("integrations_channels.id", ondelete="SET NULL"),
        nullable=True,
    )
    integration_name: Mapped[str] = mapped_column(String(120))
    provider: Mapped[str] = mapped_column(String(32))
    source_type: Mapped[str] = mapped_column(String(16))
    source_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    source_title: Mapped[str] = mapped_column(String(200))
    status: Mapped[str] = mapped_column(String(16))
    caption: Mapped[str] = mapped_column(Text, default="")
    image_urls: Mapped[list[str]] = mapped_column(JSONB, default=list)
    external_id: Mapped[str] = mapped_column(String(255), default="")
    external_url: Mapped[str] = mapped_column(String(500), default="")
    error_message: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
