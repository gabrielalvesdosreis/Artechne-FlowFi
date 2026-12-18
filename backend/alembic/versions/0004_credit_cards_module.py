"""credit_cards_module

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-18 04:20:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0004"
down_revision: str | Sequence[str] | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Cria tabelas de cartões, compras parceladas, quitações e vínculo com compromissos."""
    op.create_table(
        "credit_cards",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("color", sa.String(length=7), nullable=False),
        sa.Column("limit_cents", sa.Integer(), nullable=False),
        sa.Column("closing_day", sa.Integer(), nullable=False),
        sa.Column("due_day", sa.Integer(), nullable=False),
        sa.Column("default_account_id", sa.Integer(), nullable=True),
        sa.Column("is_archived", sa.Boolean(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("limit_cents > 0", name=op.f("ck_credit_cards_positive_card_limit")),
        sa.CheckConstraint(
            "closing_day >= 1 AND closing_day <= 31",
            name=op.f("ck_credit_cards_valid_card_closing_day"),
        ),
        sa.CheckConstraint(
            "due_day >= 1 AND due_day <= 31",
            name=op.f("ck_credit_cards_valid_card_due_day"),
        ),
        sa.CheckConstraint(
            "length(trim(name)) > 0",
            name=op.f("ck_credit_cards_non_empty_card_name"),
        ),
        sa.ForeignKeyConstraint(
            ["default_account_id"],
            ["accounts.id"],
            name=op.f("fk_credit_cards_default_account_id_accounts"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_credit_cards")),
    )

    op.create_table(
        "card_entries",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("credit_card_id", sa.Integer(), nullable=False),
        sa.Column("category_id", sa.Integer(), nullable=True),
        sa.Column("commitment_id", sa.Integer(), nullable=True),
        sa.Column("description", sa.String(length=255), nullable=False),
        sa.Column("total_purchase_cents", sa.Integer(), nullable=False),
        sa.Column("installment_amount_cents", sa.Integer(), nullable=False),
        sa.Column("installment_number", sa.Integer(), nullable=False),
        sa.Column("installment_total", sa.Integer(), nullable=False),
        sa.Column("installment_group_id", sa.String(length=36), nullable=False),
        sa.Column("purchased_on", sa.Date(), nullable=False),
        sa.Column("statement_month", sa.String(length=7), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "total_purchase_cents > 0",
            name=op.f("ck_card_entries_positive_card_total_purchase"),
        ),
        sa.CheckConstraint(
            "installment_amount_cents > 0",
            name=op.f("ck_card_entries_positive_card_installment_amount"),
        ),
        sa.CheckConstraint(
            "installment_number >= 1",
            name=op.f("ck_card_entries_positive_card_installment_number"),
        ),
        sa.CheckConstraint(
            "installment_total >= 1 AND installment_number <= installment_total",
            name=op.f("ck_card_entries_valid_card_installment_bounds"),
        ),
        sa.CheckConstraint(
            "length(trim(description)) > 0",
            name=op.f("ck_card_entries_non_empty_card_entry_desc"),
        ),
        sa.ForeignKeyConstraint(
            ["category_id"],
            ["categories.id"],
            name=op.f("fk_card_entries_category_id_categories"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["commitment_id"],
            ["monthly_commitments.id"],
            name=op.f("fk_card_entries_commitment_id_monthly_commitments"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["credit_card_id"],
            ["credit_cards.id"],
            name=op.f("fk_card_entries_credit_card_id_credit_cards"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_card_entries")),
    )
    with op.batch_alter_table("card_entries", schema=None) as batch_op:
        batch_op.create_index(
            "ix_card_entries_card_statement", ["credit_card_id", "statement_month"], unique=False
        )
        batch_op.create_index(
            batch_op.f("ix_card_entries_commitment_id"), ["commitment_id"], unique=False
        )
        batch_op.create_index(
            "ix_card_entries_installment_group", ["installment_group_id"], unique=False
        )

    op.create_table(
        "card_statement_payments",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("credit_card_id", sa.Integer(), nullable=False),
        sa.Column("statement_month", sa.String(length=7), nullable=False),
        sa.Column("amount_cents", sa.Integer(), nullable=False),
        sa.Column("paid_on", sa.Date(), nullable=False),
        sa.Column("account_id", sa.Integer(), nullable=False),
        sa.Column("transaction_id", sa.Integer(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "amount_cents > 0",
            name=op.f("ck_card_statement_payments_positive_statement_payment_amount"),
        ),
        sa.ForeignKeyConstraint(
            ["account_id"],
            ["accounts.id"],
            name=op.f("fk_card_statement_payments_account_id_accounts"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["credit_card_id"],
            ["credit_cards.id"],
            name=op.f("fk_card_statement_payments_credit_card_id_credit_cards"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["transaction_id"],
            ["transactions.id"],
            name=op.f("fk_card_statement_payments_transaction_id_transactions"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_card_statement_payments")),
        sa.UniqueConstraint(
            "credit_card_id",
            "statement_month",
            name=op.f("uq_card_statement_payments_credit_card_id"),
        ),
    )

    with op.batch_alter_table("monthly_commitments", schema=None) as batch_op:
        batch_op.add_column(sa.Column("credit_card_id", sa.Integer(), nullable=True))
        batch_op.create_index(
            batch_op.f("ix_monthly_commitments_credit_card_id"), ["credit_card_id"], unique=False
        )
        batch_op.create_foreign_key(
            batch_op.f("fk_monthly_commitments_credit_card_id_credit_cards"),
            "credit_cards",
            ["credit_card_id"],
            ["id"],
            ondelete="SET NULL",
        )


def downgrade() -> None:
    """Remove tabelas de cartões de crédito e vínculo em monthly_commitments."""
    with op.batch_alter_table("monthly_commitments", schema=None) as batch_op:
        batch_op.drop_constraint(
            batch_op.f("fk_monthly_commitments_credit_card_id_credit_cards"),
            type_="foreignkey",
        )
        batch_op.drop_index(batch_op.f("ix_monthly_commitments_credit_card_id"))
        batch_op.drop_column("credit_card_id")

    op.drop_table("card_statement_payments")

    with op.batch_alter_table("card_entries", schema=None) as batch_op:
        batch_op.drop_index("ix_card_entries_installment_group")
        batch_op.drop_index(batch_op.f("ix_card_entries_commitment_id"))
        batch_op.drop_index("ix_card_entries_card_statement")
    op.drop_table("card_entries")

    op.drop_table("credit_cards")
