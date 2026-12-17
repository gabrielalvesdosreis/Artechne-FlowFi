"""Modelo ORM de lançamentos e transferências financeiras."""

from datetime import date

from sqlalchemy import CheckConstraint, Date, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, TimestampMixin


class Transaction(TimestampMixin, Base):
    """Registro financeiro único com valor positivo e direção explícita (in/out)."""

    __tablename__ = "transactions"
    __table_args__ = (
        CheckConstraint(
            "type IN ('income', 'expense', 'transfer')",
            name="valid_transaction_type",
        ),
        CheckConstraint(
            "direction IN ('in', 'out')",
            name="valid_transaction_direction",
        ),
        CheckConstraint(
            "(type = 'income' AND direction = 'in') "
            "OR (type = 'expense' AND direction = 'out') "
            "OR (type = 'transfer' AND transfer_group_id IS NOT NULL)",
            name="consistent_type_direction",
        ),
        CheckConstraint("amount_cents > 0", name="positive_amount_cents"),
        CheckConstraint("status IN ('settled', 'pending')", name="valid_transaction_status"),
        CheckConstraint("length(trim(description)) > 0", name="non_empty_description"),
        Index("ix_transactions_occurred_on", "occurred_on"),
        Index("ix_transactions_account_date", "account_id", "occurred_on"),
        Index("ix_transactions_category_date", "category_id", "occurred_on"),
        Index("ix_transactions_type_date", "type", "occurred_on"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    account_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("accounts.id", ondelete="RESTRICT"),
        nullable=False,
    )
    category_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("categories.id", ondelete="RESTRICT"),
        nullable=True,
    )
    type: Mapped[str] = mapped_column(String(16), nullable=False)
    direction: Mapped[str] = mapped_column(String(8), nullable=False)
    amount_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    occurred_on: Mapped[date] = mapped_column(Date, nullable=False)
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="settled")
    transfer_group_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    commitment_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("monthly_commitments.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    billing_month: Mapped[str | None] = mapped_column(String(7), nullable=True, index=True)
