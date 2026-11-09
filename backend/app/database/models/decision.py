
import uuid
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import (
    DateTime,
    Index,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.database.base import Base


class Decision(Base):
    """Audit record for an executed supply-chain decision."""

    __tablename__ = "decisions"

    __table_args__ = (
        UniqueConstraint(
            "idempotency_key",
            name="uq_decisions_idempotency_key",
        ),
        Index("ix_decisions_shipment_id", "shipment_id"),
        Index("ix_decisions_created_at", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    idempotency_key: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    shipment_id: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    selected_action: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    estimated_cost: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
    )

    currency: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
        default="INR",
    )

    delay_probability: Mapped[Decimal] = mapped_column(
        Numeric(7, 6),
        nullable=False,
    )

    scenario_delay_probability: Mapped[Decimal] = mapped_column(
        Numeric(7, 6),
        nullable=False,
    )

    risk_status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="EXECUTED",
    )

    recommendation_snapshot: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )