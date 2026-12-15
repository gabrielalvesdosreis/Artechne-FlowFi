"""Testes de integridade referencial, restrições de domínio e separação visual/financeira."""

from datetime import date

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.accounts.models import Account
from app.modules.categories.models import Category
from app.modules.dashboards.models import Dashboard, DashboardWidget
from app.modules.transactions.models import Transaction


def test_integer_cents_constraint_rejects_non_positive_amounts(db_session: Session) -> None:
    """Transações devem armazenar centavos inteiros estritamente positivos."""
    account = Account(name="Conta Principal", type="checking", initial_balance_cents=100_000)
    db_session.add(account)
    db_session.commit()

    invalid_tx = Transaction(
        account_id=account.id,
        type="expense",
        direction="out",
        amount_cents=0,
        occurred_on=date(2026, 12, 1),
        description="Valor inválido",
    )
    db_session.add(invalid_tx)

    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_restrict_prevents_deleting_referenced_account_or_category(db_session: Session) -> None:
    """ON DELETE RESTRICT impede apagar conta ou categoria usada em lançamentos."""
    account = Account(name="Carteira", type="cash")
    parent_cat = Category(name="Moradia", kind="expense")
    db_session.add_all([account, parent_cat])
    db_session.flush()

    sub_cat = Category(name="Energia", kind="expense", parent_id=parent_cat.id)
    db_session.add(sub_cat)
    db_session.flush()

    tx = Transaction(
        account_id=account.id,
        category_id=sub_cat.id,
        type="expense",
        direction="out",
        amount_cents=25_490,
        occurred_on=date(2026, 12, 2),
        description="Conta de luz",
    )
    db_session.add(tx)
    db_session.commit()

    db_session.delete(account)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    db_session.delete(sub_cat)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_deleting_dashboard_cascades_widgets_without_affecting_transactions(
    db_session: Session,
) -> None:
    """Camada visual pode ser removida em cascata sem impactar registros financeiros."""
    account = Account(name="Banco", type="checking")
    db_session.add(account)
    db_session.flush()

    tx = Transaction(
        account_id=account.id,
        type="income",
        direction="in",
        amount_cents=500_000,
        occurred_on=date(2026, 12, 5),
        description="Salário",
    )
    dashboard = Dashboard(name="Visão Geral", is_default=True)
    db_session.add_all([tx, dashboard])
    db_session.flush()

    widget = DashboardWidget(
        dashboard_id=dashboard.id,
        title="Saldo Total",
        widget_type="kpi_card",
        layout_json={"x": 0, "y": 0, "w": 4, "h": 2},
        data_config_json={"metric": "balance_total"},
        visual_config_json={"format": "currency"},
    )
    db_session.add(widget)
    db_session.commit()

    db_session.delete(dashboard)
    db_session.commit()

    remaining_widgets = db_session.scalars(select(DashboardWidget)).all()
    remaining_transactions = db_session.scalars(select(Transaction)).all()
    assert remaining_widgets == []
    assert len(remaining_transactions) == 1
    assert remaining_transactions[0].amount_cents == 500_000
