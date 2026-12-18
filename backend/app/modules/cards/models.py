"""Modelos ORM para cartões de crédito, compras parceladas e pagamento de faturas."""

from datetime import date

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, TimestampMixin


class CreditCard(TimestampMixin, Base):
    """Cadastro de cartão de crédito com limite, fechamento, vencimento e cor."""

    __tablename__ = "credit_cards"
    __table_args__ = (
        CheckConstraint("limit_cents > 0", name="positive_card_limit"),
        CheckConstraint("closing_day >= 1 AND closing_day <= 31", name="valid_card_closing_day"),
        CheckConstraint("due_day >= 1 AND due_day <= 31", name="valid_card_due_day"),
        CheckConstraint(
            "ownership_type IN ('pf', 'pj')",
            name="valid_card_ownership_type",
        ),
        CheckConstraint("length(trim(name)) > 0", name="non_empty_card_name"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    ownership_type: Mapped[str] = mapped_column(String(8), nullable=False, default="pf")
    color: Mapped[str] = mapped_column(String(7), nullable=False, default="#820AD1")
    limit_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    closing_day: Mapped[int] = mapped_column(Integer, nullable=False)
    due_day: Mapped[int] = mapped_column(Integer, nullable=False)
    default_account_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("accounts.id", ondelete="SET NULL"),
        nullable=True,
    )
    is_archived: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class CardEntry(TimestampMixin, Base):
    """Lançamento em cartão de crédito (à vista ou parcela individual de compra Nx)."""

    __tablename__ = "card_entries"
    __table_args__ = (
        CheckConstraint("total_purchase_cents > 0", name="positive_card_total_purchase"),
        CheckConstraint("installment_amount_cents > 0", name="positive_card_installment_amount"),
        CheckConstraint("installment_number >= 1", name="positive_card_installment_number"),
        CheckConstraint(
            "installment_total >= 1 AND installment_number <= installment_total",
            name="valid_card_installment_bounds",
        ),
        CheckConstraint("length(trim(description)) > 0", name="non_empty_card_entry_desc"),
        Index("ix_card_entries_card_statement", "credit_card_id", "statement_month"),
        Index("ix_card_entries_installment_group", "installment_group_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    credit_card_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("credit_cards.id", ondelete="RESTRICT"),
        nullable=False,
    )
    category_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("categories.id", ondelete="RESTRICT"),
        nullable=True,
    )
    commitment_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("monthly_commitments.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    total_purchase_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    installment_amount_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    installment_number: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    installment_total: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    installment_group_id: Mapped[str] = mapped_column(String(36), nullable=False)
    purchased_on: Mapped[date] = mapped_column(Date, nullable=False)
    statement_month: Mapped[str] = mapped_column(String(7), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class CardStatementPayment(TimestampMixin, Base):
    """Quitação de fatura por cartão e competência, vinculada à conta debitada."""

    __tablename__ = "card_statement_payments"
    __table_args__ = (
        CheckConstraint("amount_cents > 0", name="positive_statement_payment_amount"),
        UniqueConstraint("credit_card_id", "statement_month"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    credit_card_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("credit_cards.id", ondelete="RESTRICT"),
        nullable=False,
    )
    statement_month: Mapped[str] = mapped_column(String(7), nullable=False)
    amount_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    paid_on: Mapped[date] = mapped_column(Date, nullable=False)
    account_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("accounts.id", ondelete="RESTRICT"),
        nullable=False,
    )
    transaction_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("transactions.id", ondelete="SET NULL"),
        nullable=True,
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
