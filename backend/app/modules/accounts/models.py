"""Modelo ORM de contas financeiras."""

from sqlalchemy import Boolean, CheckConstraint, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, TimestampMixin


class Account(TimestampMixin, Base):
    """Representa uma conta financeira (conta corrente, carteira, poupança ou investimento)."""

    __tablename__ = "accounts"
    __table_args__ = (
        CheckConstraint(
            "type IN ('checking', 'cash', 'savings', 'investment')",
            name="valid_account_type",
        ),
        CheckConstraint(
            "ownership_type IN ('pf', 'pj')",
            name="valid_account_ownership_type",
        ),
        CheckConstraint("length(trim(name)) > 0", name="non_empty_name"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    type: Mapped[str] = mapped_column(String(32), nullable=False, default="checking")
    ownership_type: Mapped[str] = mapped_column(String(8), nullable=False, default="pf")
    initial_balance_cents: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="BRL")
    color: Mapped[str] = mapped_column(String(7), nullable=False, default="#3B82F6")
    is_archived: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
