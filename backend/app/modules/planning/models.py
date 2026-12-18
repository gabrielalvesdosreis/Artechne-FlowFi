"""Modelos ORM para salário, faturamentos externos e compromissos mensais recorrentes."""

from datetime import date

from sqlalchemy import Boolean, CheckConstraint, Date, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, TimestampMixin


class SalaryProfile(TimestampMixin, Base):
    """Configuração editável de salário, janela de recebimento e meta de reserva."""

    __tablename__ = "salary_profiles"
    __table_args__ = (
        CheckConstraint("amount_cents > 0", name="positive_salary_amount"),
        CheckConstraint(
            "payday_rule IN ('fixed_day', 'business_day', 'manual')",
            name="valid_payday_rule",
        ),
        CheckConstraint(
            "payday_value IS NULL OR (payday_value >= 1 AND payday_value <= 31)",
            name="valid_payday_value",
        ),
        CheckConstraint(
            "reserve_strategy IN ('surplus', 'fixed_amount', 'percent')",
            name="valid_reserve_strategy",
        ),
        CheckConstraint("reserve_value >= 0", name="non_negative_reserve_value"),
        CheckConstraint("safety_buffer_cents >= 0", name="non_negative_safety_buffer"),
        CheckConstraint("length(trim(name)) > 0", name="non_empty_salary_name"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False, default="Salário Principal")
    amount_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    payday_rule: Mapped[str] = mapped_column(String(24), nullable=False, default="manual")
    payday_value: Mapped[int | None] = mapped_column(Integer, nullable=True)
    next_payday_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    target_account_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("accounts.id", ondelete="RESTRICT"),
        nullable=False,
    )
    reserve_strategy: Mapped[str] = mapped_column(String(24), nullable=False, default="surplus")
    reserve_value: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    safety_buffer_cents: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class ExternalRevenue(TimestampMixin, Base):
    """Lançamentos de faturamentos externos, projetos ou receitas eventuais."""

    __tablename__ = "external_revenues"
    __table_args__ = (
        CheckConstraint("amount_cents > 0", name="positive_revenue_amount"),
        CheckConstraint(
            "status IN ('expected', 'invoiced', 'received')",
            name="valid_revenue_status",
        ),
        CheckConstraint("length(trim(description)) > 0", name="non_empty_revenue_desc"),
        Index("ix_external_revenues_expected_on", "expected_on"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    client_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    amount_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    expected_on: Mapped[date] = mapped_column(Date, nullable=False)
    received_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="expected")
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
    transaction_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("transactions.id", ondelete="SET NULL"),
        nullable=True,
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class MonthlyCommitment(TimestampMixin, Base):
    """Contas fixas e gastos mensais recorrentes (boleto/débito ou cartão de crédito)."""

    __tablename__ = "monthly_commitments"
    __table_args__ = (
        CheckConstraint("amount_cents > 0", name="positive_commitment_amount"),
        CheckConstraint("due_day >= 1 AND due_day <= 31", name="valid_commitment_due_day"),
        CheckConstraint(
            "payment_method IN ('boleto_debit', 'credit_card')",
            name="valid_commitment_payment_method",
        ),
        CheckConstraint(
            "expense_nature IN ('fixed', 'variable')",
            name="valid_commitment_nature",
        ),
        CheckConstraint("length(trim(description)) > 0", name="non_empty_commitment_desc"),
        Index("ix_monthly_commitments_due_day", "due_day"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    category_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("categories.id", ondelete="RESTRICT"),
        nullable=True,
    )
    amount_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    due_day: Mapped[int] = mapped_column(Integer, nullable=False)
    payment_method: Mapped[str] = mapped_column(String(24), nullable=False, default="boleto_debit")
    expense_nature: Mapped[str] = mapped_column(String(24), nullable=False, default="fixed")
    account_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("accounts.id", ondelete="RESTRICT"),
        nullable=True,
    )
    credit_card_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("credit_cards.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    card_label: Mapped[str | None] = mapped_column(String(80), nullable=True)
    color: Mapped[str] = mapped_column(String(7), nullable=False, default="#1C3294")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
