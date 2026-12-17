"""planning_module

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-17 13:45:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0003"
down_revision: str | Sequence[str] | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Cria tabelas de planejamento financeiro e vínculos em transactions."""
    op.create_table(
        "salary_profiles",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("amount_cents", sa.Integer(), nullable=False),
        sa.Column("payday_rule", sa.String(length=24), nullable=False),
        sa.Column("payday_value", sa.Integer(), nullable=True),
        sa.Column("next_payday_on", sa.Date(), nullable=True),
        sa.Column("target_account_id", sa.Integer(), nullable=False),
        sa.Column("reserve_strategy", sa.String(length=24), nullable=False),
        sa.Column("reserve_value", sa.Integer(), nullable=False),
        sa.Column("safety_buffer_cents", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "amount_cents > 0",
            name=op.f("ck_salary_profiles_positive_salary_amount"),
        ),
        sa.CheckConstraint(
            "payday_rule IN ('fixed_day', 'business_day', 'manual')",
            name=op.f("ck_salary_profiles_valid_payday_rule"),
        ),
        sa.CheckConstraint(
            "payday_value IS NULL OR (payday_value >= 1 AND payday_value <= 31)",
            name=op.f("ck_salary_profiles_valid_payday_value"),
        ),
        sa.CheckConstraint(
            "reserve_strategy IN ('surplus', 'fixed_amount', 'percent')",
            name=op.f("ck_salary_profiles_valid_reserve_strategy"),
        ),
        sa.CheckConstraint(
            "reserve_value >= 0",
            name=op.f("ck_salary_profiles_non_negative_reserve_value"),
        ),
        sa.CheckConstraint(
            "safety_buffer_cents >= 0",
            name=op.f("ck_salary_profiles_non_negative_safety_buffer"),
        ),
        sa.CheckConstraint(
            "length(trim(name)) > 0",
            name=op.f("ck_salary_profiles_non_empty_salary_name"),
        ),
        sa.ForeignKeyConstraint(
            ["target_account_id"],
            ["accounts.id"],
            name=op.f("fk_salary_profiles_target_account_id_accounts"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_salary_profiles")),
    )

    op.create_table(
        "monthly_commitments",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("description", sa.String(length=255), nullable=False),
        sa.Column("category_id", sa.Integer(), nullable=True),
        sa.Column("amount_cents", sa.Integer(), nullable=False),
        sa.Column("due_day", sa.Integer(), nullable=False),
        sa.Column("payment_method", sa.String(length=24), nullable=False),
        sa.Column("expense_nature", sa.String(length=24), nullable=False),
        sa.Column("account_id", sa.Integer(), nullable=True),
        sa.Column("card_label", sa.String(length=80), nullable=True),
        sa.Column("color", sa.String(length=7), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "amount_cents > 0", name=op.f("ck_monthly_commitments_positive_commitment_amount")
        ),
        sa.CheckConstraint(
            "due_day >= 1 AND due_day <= 31",
            name=op.f("ck_monthly_commitments_valid_commitment_due_day"),
        ),
        sa.CheckConstraint(
            "payment_method IN ('boleto_debit', 'credit_card')",
            name=op.f("ck_monthly_commitments_valid_commitment_payment_method"),
        ),
        sa.CheckConstraint(
            "expense_nature IN ('fixed', 'variable')",
            name=op.f("ck_monthly_commitments_valid_commitment_nature"),
        ),
        sa.CheckConstraint(
            "length(trim(description)) > 0",
            name=op.f("ck_monthly_commitments_non_empty_commitment_desc"),
        ),
        sa.ForeignKeyConstraint(
            ["account_id"],
            ["accounts.id"],
            name=op.f("fk_monthly_commitments_account_id_accounts"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["category_id"],
            ["categories.id"],
            name=op.f("fk_monthly_commitments_category_id_categories"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_monthly_commitments")),
    )
    with op.batch_alter_table("monthly_commitments", schema=None) as batch_op:
        batch_op.create_index("ix_monthly_commitments_due_day", ["due_day"], unique=False)

    op.create_table(
        "external_revenues",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("description", sa.String(length=255), nullable=False),
        sa.Column("client_name", sa.String(length=120), nullable=True),
        sa.Column("amount_cents", sa.Integer(), nullable=False),
        sa.Column("expected_on", sa.Date(), nullable=False),
        sa.Column("received_on", sa.Date(), nullable=True),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("account_id", sa.Integer(), nullable=False),
        sa.Column("category_id", sa.Integer(), nullable=True),
        sa.Column("transaction_id", sa.Integer(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "amount_cents > 0", name=op.f("ck_external_revenues_positive_revenue_amount")
        ),
        sa.CheckConstraint(
            "status IN ('expected', 'invoiced', 'received')",
            name=op.f("ck_external_revenues_valid_revenue_status"),
        ),
        sa.CheckConstraint(
            "length(trim(description)) > 0",
            name=op.f("ck_external_revenues_non_empty_revenue_desc"),
        ),
        sa.ForeignKeyConstraint(
            ["account_id"],
            ["accounts.id"],
            name=op.f("fk_external_revenues_account_id_accounts"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["category_id"],
            ["categories.id"],
            name=op.f("fk_external_revenues_category_id_categories"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["transaction_id"],
            ["transactions.id"],
            name=op.f("fk_external_revenues_transaction_id_transactions"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_external_revenues")),
    )
    with op.batch_alter_table("external_revenues", schema=None) as batch_op:
        batch_op.create_index("ix_external_revenues_expected_on", ["expected_on"], unique=False)

    with op.batch_alter_table("transactions", schema=None) as batch_op:
        batch_op.add_column(sa.Column("commitment_id", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("billing_month", sa.String(length=7), nullable=True))
        batch_op.create_index(
            batch_op.f("ix_transactions_commitment_id"), ["commitment_id"], unique=False
        )
        batch_op.create_index(
            batch_op.f("ix_transactions_billing_month"), ["billing_month"], unique=False
        )
        batch_op.create_foreign_key(
            batch_op.f("fk_transactions_commitment_id_monthly_commitments"),
            "monthly_commitments",
            ["commitment_id"],
            ["id"],
            ondelete="SET NULL",
        )


def downgrade() -> None:
    """Remove tabelas e colunas de planejamento mantendo dados históricos anteriores."""
    with op.batch_alter_table("transactions", schema=None) as batch_op:
        batch_op.drop_constraint(
            batch_op.f("fk_transactions_commitment_id_monthly_commitments"),
            type_="foreignkey",
        )
        batch_op.drop_index(batch_op.f("ix_transactions_billing_month"))
        batch_op.drop_index(batch_op.f("ix_transactions_commitment_id"))
        batch_op.drop_column("billing_month")
        batch_op.drop_column("commitment_id")

    with op.batch_alter_table("external_revenues", schema=None) as batch_op:
        batch_op.drop_index("ix_external_revenues_expected_on")
    op.drop_table("external_revenues")

    with op.batch_alter_table("monthly_commitments", schema=None) as batch_op:
        batch_op.drop_index("ix_monthly_commitments_due_day")
    op.drop_table("monthly_commitments")

    op.drop_table("salary_profiles")
