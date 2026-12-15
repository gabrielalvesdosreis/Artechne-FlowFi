"""add_transaction_direction

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-07 01:15:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0002"
down_revision: str | Sequence[str] | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Adiciona coluna direction e garante consistência entre type e direction."""
    with op.batch_alter_table("transactions", schema=None) as batch_op:
        batch_op.add_column(sa.Column("direction", sa.String(length=8), nullable=True))

    op.execute(
        "UPDATE transactions SET direction = CASE WHEN type = 'income' THEN 'in' ELSE 'out' END"
    )

    with op.batch_alter_table("transactions", schema=None) as batch_op:
        batch_op.alter_column("direction", existing_type=sa.String(length=8), nullable=False)
        batch_op.create_check_constraint(
            "valid_transaction_direction",
            "direction IN ('in', 'out')",
        )
        batch_op.create_check_constraint(
            "consistent_type_direction",
            "(type = 'income' AND direction = 'in') "
            "OR (type = 'expense' AND direction = 'out') "
            "OR (type = 'transfer' AND transfer_group_id IS NOT NULL)",
        )


def downgrade() -> None:
    """Remove coluna direction e constraints associadas."""
    with op.batch_alter_table("transactions", schema=None) as batch_op:
        batch_op.drop_constraint("consistent_type_direction", type_="check")
        batch_op.drop_constraint("valid_transaction_direction", type_="check")
        batch_op.drop_column("direction")
