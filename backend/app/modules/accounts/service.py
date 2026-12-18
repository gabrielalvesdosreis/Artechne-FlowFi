"""Serviço de negócio e cálculo de saldos para contas financeiras."""

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError
from app.modules.accounts.models import Account
from app.modules.accounts.schemas import (
    AccountCreate,
    AccountRead,
    AccountUpdate,
    OwnershipType,
)
from app.modules.transactions.models import Transaction
from app.shared.db_helpers import get_or_404


class AccountService:
    """Gerencia ciclo de vida de contas e cálculo agregado de saldos em SQL."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def _fetch_balance_deltas(
        self, account_ids: list[int] | None = None
    ) -> dict[int, tuple[int, int]]:
        """Calcula deltas (settled, total_com_pending) por conta em uma única query."""
        signed_amount = case(
            (Transaction.direction == "in", Transaction.amount_cents),
            else_=-Transaction.amount_cents,
        )
        settled_expr = func.coalesce(
            func.sum(case((Transaction.status == "settled", signed_amount), else_=0)),
            0,
        )
        projected_expr = func.coalesce(func.sum(signed_amount), 0)

        stmt = select(Transaction.account_id, settled_expr, projected_expr).group_by(
            Transaction.account_id
        )
        if account_ids is not None:
            if not account_ids:
                return {}
            stmt = stmt.where(Transaction.account_id.in_(account_ids))

        rows = self.db.execute(stmt).all()
        return {int(row[0]): (int(row[1]), int(row[2])) for row in rows}

    @staticmethod
    def _to_read(account: Account, deltas: tuple[int, int]) -> AccountRead:
        settled_delta, projected_delta = deltas
        return AccountRead(
            id=account.id,
            name=account.name,
            type=account.type,  # type: ignore[arg-type]
            ownership_type=account.ownership_type,  # type: ignore[arg-type]
            initial_balance_cents=account.initial_balance_cents,
            current_balance_cents=account.initial_balance_cents + settled_delta,
            projected_balance_cents=account.initial_balance_cents + projected_delta,
            currency=account.currency,
            color=account.color,
            is_archived=account.is_archived,
            created_at=account.created_at,
            updated_at=account.updated_at,
        )

    def list_accounts(
        self,
        *,
        include_archived: bool = False,
        ownership_type: OwnershipType | None = None,
    ) -> list[AccountRead]:
        """Lista contas ordenadas por nome com saldos consolidados."""
        stmt = select(Account).order_by(Account.is_archived.asc(), Account.name.asc())
        if not include_archived:
            stmt = stmt.where(Account.is_archived.is_(False))
        if ownership_type is not None:
            stmt = stmt.where(Account.ownership_type == ownership_type)
        accounts = list(self.db.scalars(stmt).all())
        deltas = self._fetch_balance_deltas([acc.id for acc in accounts])
        return [self._to_read(acc, deltas.get(acc.id, (0, 0))) for acc in accounts]

    def get_account(self, account_id: int) -> AccountRead:
        """Retorna detalhes e saldo atualizado de uma conta."""
        account = get_or_404(self.db, Account, account_id, "Conta não encontrada.")
        deltas = self._fetch_balance_deltas([account.id])
        return self._to_read(account, deltas.get(account.id, (0, 0)))

    def create_account(self, payload: AccountCreate) -> AccountRead:
        """Cria uma nova conta normalizando código da moeda."""
        account = Account(
            name=payload.name,
            type=payload.type,
            ownership_type=payload.ownership_type,
            initial_balance_cents=payload.initial_balance_cents,
            currency=payload.currency.upper(),
            color=payload.color,
        )
        self.db.add(account)
        self.db.commit()
        self.db.refresh(account)
        return self._to_read(account, (0, 0))

    def update_account(self, account_id: int, payload: AccountUpdate) -> AccountRead:
        """Atualiza campos informados da conta e recalcula saldo."""
        account = get_or_404(self.db, Account, account_id, "Conta não encontrada.")
        updates = payload.model_dump(exclude_unset=True)
        if "currency" in updates and updates["currency"] is not None:
            updates["currency"] = updates["currency"].upper()
        for field, value in updates.items():
            setattr(account, field, value)
        self.db.commit()
        self.db.refresh(account)
        deltas = self._fetch_balance_deltas([account.id])
        return self._to_read(account, deltas.get(account.id, (0, 0)))

    def delete_account(self, account_id: int) -> None:
        """Exclui conta apenas se não houver lançamentos associados."""
        account = get_or_404(self.db, Account, account_id, "Conta não encontrada.")
        has_tx = self.db.scalar(
            select(Transaction.id).where(Transaction.account_id == account_id).limit(1)
        )
        if has_tx is not None:
            raise ConflictError(
                "Esta conta possui lançamentos vinculados. Arquive-a em vez de excluir.",
                code="account_in_use",
            )
        self.db.delete(account)
        self.db.commit()
