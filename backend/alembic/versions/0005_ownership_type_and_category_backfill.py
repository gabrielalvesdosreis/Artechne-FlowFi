"""ownership_type_and_category_backfill

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-18 17:10:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0005"
down_revision: str | Sequence[str] | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _ensure_fallback_category(conn: sa.Connection, *, kind: str, color: str) -> int:
    existing_id = conn.execute(
        sa.text(
            "SELECT id FROM categories "
            "WHERE kind = :kind AND lower(trim(name)) = 'outros' AND parent_id IS NULL "
            "LIMIT 1"
        ),
        {"kind": kind},
    ).scalar()
    if existing_id is not None:
        conn.execute(
            sa.text("UPDATE categories SET is_archived = 0 WHERE id = :id"),
            {"id": int(existing_id)},
        )
        return int(existing_id)

    res = conn.execute(
        sa.text(
            "INSERT INTO categories "
            "(name, kind, parent_id, color, is_archived, created_at, updated_at) "
            "VALUES (:name, :kind, NULL, :color, 0, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
        ),
        {"name": "Outros", "kind": kind, "color": color},
    )
    if res.lastrowid is not None:
        return int(res.lastrowid)
    created_id = conn.execute(
        sa.text(
            "SELECT id FROM categories "
            "WHERE kind = :kind AND lower(trim(name)) = 'outros' AND parent_id IS NULL "
            "LIMIT 1"
        ),
        {"kind": kind},
    ).scalar_one()
    return int(created_id)


def _backfill_uncategorized_records() -> None:
    conn = op.get_bind()

    uncat_income_tx = int(
        conn.execute(
            sa.text(
                "SELECT COUNT(id) FROM transactions WHERE type = 'income' AND category_id IS NULL"
            )
        ).scalar()
        or 0
    )
    uncat_revenues = int(
        conn.execute(
            sa.text("SELECT COUNT(id) FROM external_revenues WHERE category_id IS NULL")
        ).scalar()
        or 0
    )
    if uncat_income_tx > 0 or uncat_revenues > 0:
        income_cat_id = _ensure_fallback_category(conn, kind="income", color="#157A4B")
        conn.execute(
            sa.text(
                "UPDATE transactions SET category_id = :cat_id "
                "WHERE type = 'income' AND category_id IS NULL"
            ),
            {"cat_id": income_cat_id},
        )
        conn.execute(
            sa.text(
                "UPDATE external_revenues SET category_id = :cat_id WHERE category_id IS NULL"
            ),
            {"cat_id": income_cat_id},
        )

    uncat_expense_tx = int(
        conn.execute(
            sa.text(
                "SELECT COUNT(id) FROM transactions WHERE type = 'expense' AND category_id IS NULL"
            )
        ).scalar()
        or 0
    )
    uncat_commitments = int(
        conn.execute(
            sa.text("SELECT COUNT(id) FROM monthly_commitments WHERE category_id IS NULL")
        ).scalar()
        or 0
    )
    uncat_card_entries = int(
        conn.execute(
            sa.text("SELECT COUNT(id) FROM card_entries WHERE category_id IS NULL")
        ).scalar()
        or 0
    )
    if uncat_expense_tx > 0 or uncat_commitments > 0 or uncat_card_entries > 0:
        expense_cat_id = _ensure_fallback_category(conn, kind="expense", color="#596070")
        conn.execute(
            sa.text(
                "UPDATE transactions SET category_id = :cat_id "
                "WHERE type = 'expense' AND category_id IS NULL"
            ),
            {"cat_id": expense_cat_id},
        )
        conn.execute(
            sa.text(
                "UPDATE monthly_commitments SET category_id = :cat_id WHERE category_id IS NULL"
            ),
            {"cat_id": expense_cat_id},
        )
        conn.execute(
            sa.text("UPDATE card_entries SET category_id = :cat_id WHERE category_id IS NULL"),
            {"cat_id": expense_cat_id},
        )


def upgrade() -> None:
    """Adiciona titularidade PF/PJ em contas e cartões e regulariza categorias nulas antigas."""
    with op.batch_alter_table("accounts", schema=None) as batch_op:
        batch_op.add_column(sa.Column("ownership_type", sa.String(length=8), nullable=True))

    op.execute("UPDATE accounts SET ownership_type = 'pf' WHERE ownership_type IS NULL")

    with op.batch_alter_table("accounts", schema=None) as batch_op:
        batch_op.alter_column(
            "ownership_type",
            existing_type=sa.String(length=8),
            nullable=False,
        )
        batch_op.create_check_constraint(
            "valid_account_ownership_type",
            "ownership_type IN ('pf', 'pj')",
        )

    with op.batch_alter_table("credit_cards", schema=None) as batch_op:
        batch_op.add_column(sa.Column("ownership_type", sa.String(length=8), nullable=True))

    op.execute("UPDATE credit_cards SET ownership_type = 'pf' WHERE ownership_type IS NULL")

    with op.batch_alter_table("credit_cards", schema=None) as batch_op:
        batch_op.alter_column(
            "ownership_type",
            existing_type=sa.String(length=8),
            nullable=False,
        )
        batch_op.create_check_constraint(
            "valid_card_ownership_type",
            "ownership_type IN ('pf', 'pj')",
        )

    _backfill_uncategorized_records()


def downgrade() -> None:
    """Remove colunas ownership_type de cartões e contas."""
    with op.batch_alter_table("credit_cards", schema=None) as batch_op:
        batch_op.drop_constraint("valid_card_ownership_type", type_="check")
        batch_op.drop_column("ownership_type")

    with op.batch_alter_table("accounts", schema=None) as batch_op:
        batch_op.drop_constraint("valid_account_ownership_type", type_="check")
        batch_op.drop_column("ownership_type")
