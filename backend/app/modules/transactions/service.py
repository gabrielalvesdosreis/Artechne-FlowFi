"""Serviço de negócio para lançamentos financeiros e transferências atômicas."""

from uuid import uuid4

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ValidationError
from app.modules.accounts.models import Account
from app.modules.categories.models import Category
from app.modules.transactions.models import Transaction
from app.modules.transactions.schemas import (
    TransactionCreate,
    TransactionFilters,
    TransactionRead,
    TransactionUpdate,
    TransferCreate,
    TransferRead,
    TransferUpdate,
)
from app.shared.db_helpers import get_or_404
from app.shared.schemas import PaginatedResponse


class TransactionService:
    """Controla validações de conta/categoria e atomicidade em transferências."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def _validate_active_account(self, account_id: int, *, label: str = "Conta") -> Account:
        account = get_or_404(self.db, Account, account_id, f"{label} não encontrada.")
        if account.is_archived:
            raise ValidationError(f"{label} arquivada não pode receber novos lançamentos.")
        return account

    def _validate_category_for_entry(
        self,
        category_id: int | None,
        entry_type: str,
        *,
        required: bool = False,
    ) -> Category | None:
        if category_id is None:
            if required:
                raise ValidationError("Selecione uma categoria para este lançamento.")
            return None
        category = get_or_404(self.db, Category, category_id, "Categoria não encontrada.")
        if category.is_archived:
            raise ValidationError("Categoria arquivada não pode receber novos lançamentos.")
        if category.kind != entry_type:
            raise ValidationError(
                "O tipo da categoria (receita/despesa) deve coincidir com o tipo do lançamento."
            )
        return category

    def _hydrate_transactions(self, rows: list[Transaction]) -> list[TransactionRead]:
        """Enriquece lista de transações com conta, categoria e contraparte em batch."""
        if not rows:
            return []

        account_ids = {tx.account_id for tx in rows}
        category_ids = {tx.category_id for tx in rows if tx.category_id is not None}
        transfer_groups = {tx.transfer_group_id for tx in rows if tx.transfer_group_id is not None}

        counterparts_by_key: dict[tuple[str, str], tuple[int, str]] = {}
        if transfer_groups:
            leg_rows = self.db.execute(
                select(
                    Transaction.transfer_group_id,
                    Transaction.direction,
                    Transaction.account_id,
                ).where(Transaction.transfer_group_id.in_(transfer_groups))
            ).all()
            for _group_id, _direction, acc_id in leg_rows:
                account_ids.add(int(acc_id))
            # Para cada perna, a contraparte possui a direção oposta no mesmo transfer_group_id.
            leg_lookup = {
                (str(group_id), str(direction)): int(acc_id)
                for group_id, direction, acc_id in leg_rows
            }
        else:
            leg_lookup = {}

        accounts = {
            acc.id: acc.name
            for acc in self.db.scalars(select(Account).where(Account.id.in_(account_ids))).all()
        }
        categories = (
            {
                cat.id: cat
                for cat in self.db.scalars(
                    select(Category).where(Category.id.in_(category_ids))
                ).all()
            }
            if category_ids
            else {}
        )

        if leg_lookup:
            for (group_id, direction), _acc_id in leg_lookup.items():
                opposite = "in" if direction == "out" else "out"
                cp_id = leg_lookup.get((group_id, opposite))
                if cp_id is not None:
                    counterparts_by_key[(group_id, direction)] = (
                        cp_id,
                        accounts.get(cp_id, "Conta removida"),
                    )

        result: list[TransactionRead] = []
        for tx in rows:
            cat = categories.get(tx.category_id) if tx.category_id else None
            cp_id: int | None = None
            cp_name: str | None = None
            if tx.transfer_group_id is not None:
                cp_info = counterparts_by_key.get((tx.transfer_group_id, tx.direction))
                if cp_info is not None:
                    cp_id, cp_name = cp_info

            result.append(
                TransactionRead(
                    id=tx.id,
                    account_id=tx.account_id,
                    account_name=accounts.get(tx.account_id, "Conta removida"),
                    category_id=tx.category_id,
                    category_name=cat.name if cat else None,
                    category_color=cat.color if cat else None,
                    type=tx.type,  # type: ignore[arg-type]
                    direction=tx.direction,  # type: ignore[arg-type]
                    amount_cents=tx.amount_cents,
                    occurred_on=tx.occurred_on,
                    description=tx.description,
                    notes=tx.notes,
                    status=tx.status,  # type: ignore[arg-type]
                    transfer_group_id=tx.transfer_group_id,
                    counterpart_account_id=cp_id,
                    counterpart_account_name=cp_name,
                    created_at=tx.created_at,
                    updated_at=tx.updated_at,
                )
            )
        return result

    def _expand_category_filter(self, category_id: int) -> list[int]:
        """Inclui subcategorias ao filtrar por uma categoria pai."""
        child_ids = list(
            self.db.scalars(select(Category.id).where(Category.parent_id == category_id)).all()
        )
        return [category_id, *child_ids]

    def list_transactions(self, filters: TransactionFilters) -> PaginatedResponse[TransactionRead]:
        """Lista lançamentos paginados aplicando filtros combinados."""
        conditions = []
        if filters.date_from is not None:
            conditions.append(Transaction.occurred_on >= filters.date_from)
        if filters.date_to is not None:
            conditions.append(Transaction.occurred_on <= filters.date_to)
        if filters.account_id is not None:
            conditions.append(Transaction.account_id == filters.account_id)
        if filters.category_id is not None:
            conditions.append(
                Transaction.category_id.in_(self._expand_category_filter(filters.category_id))
            )
        if filters.type is not None:
            conditions.append(Transaction.type == filters.type)
        if filters.status is not None:
            conditions.append(Transaction.status == filters.status)
        if filters.search and filters.search.strip():
            term = f"%{filters.search.strip()}%"
            conditions.append(
                or_(Transaction.description.ilike(term), Transaction.notes.ilike(term))
            )

        count_stmt = select(func.count(Transaction.id)).where(*conditions)
        total = int(self.db.scalar(count_stmt) or 0)

        rows_stmt = (
            select(Transaction)
            .where(*conditions)
            .order_by(Transaction.occurred_on.desc(), Transaction.id.desc())
            .limit(filters.limit)
            .offset(filters.offset)
        )
        rows = list(self.db.scalars(rows_stmt).all())
        return PaginatedResponse(
            items=self._hydrate_transactions(rows),
            total=total,
            limit=filters.limit,
            offset=filters.offset,
        )

    def get_transaction(self, transaction_id: int) -> TransactionRead:
        """Retorna um lançamento enriquecido pelo ID."""
        tx = get_or_404(self.db, Transaction, transaction_id, "Lançamento não encontrado.")
        return self._hydrate_transactions([tx])[0]

    def create_transaction(self, payload: TransactionCreate) -> TransactionRead:
        """Cria um lançamento de receita ou despesa com direção derivada automaticamente."""
        self._validate_active_account(payload.account_id)
        self._validate_category_for_entry(payload.category_id, payload.type, required=True)

        direction = "in" if payload.type == "income" else "out"
        tx = Transaction(
            account_id=payload.account_id,
            category_id=payload.category_id,
            type=payload.type,
            direction=direction,
            amount_cents=payload.amount_cents,
            occurred_on=payload.occurred_on,
            description=payload.description,
            notes=payload.notes.strip() if payload.notes else None,
            status=payload.status,
        )
        self.db.add(tx)
        self.db.commit()
        self.db.refresh(tx)
        return self._hydrate_transactions([tx])[0]

    def update_transaction(
        self,
        transaction_id: int,
        payload: TransactionUpdate,
    ) -> TransactionRead:
        """Atualiza lançamento; se for perna de transferência, sincroniza o par atomicamente."""
        tx = get_or_404(self.db, Transaction, transaction_id, "Lançamento não encontrado.")
        updates = payload.model_dump(exclude_unset=True)

        if tx.type == "transfer":
            forbidden = {"account_id", "type", "category_id"} & updates.keys()
            if forbidden:
                raise ValidationError(
                    "Para alterar contas ou tipo de uma transferência, "
                    "edite o grupo da transferência.",
                    code="transfer_leg_update_restricted",
                )
            self._apply_shared_transfer_updates(tx.transfer_group_id, updates)
            self.db.commit()
            self.db.refresh(tx)
            return self._hydrate_transactions([tx])[0]

        next_type = updates.get("type", tx.type)
        next_account_id = updates.get("account_id", tx.account_id)
        next_category_id = updates["category_id"] if "category_id" in updates else tx.category_id

        if "account_id" in updates:
            self._validate_active_account(next_account_id)
        if "category_id" in updates or "type" in updates:
            self._validate_category_for_entry(next_category_id, next_type, required=True)

        if "notes" in updates and updates["notes"] is not None:
            updates["notes"] = updates["notes"].strip() or None

        for field, value in updates.items():
            setattr(tx, field, value)
        tx.direction = "in" if next_type == "income" else "out"

        self.db.commit()
        self.db.refresh(tx)
        return self._hydrate_transactions([tx])[0]

    def _apply_shared_transfer_updates(
        self,
        transfer_group_id: str | None,
        updates: dict,
    ) -> list[Transaction]:
        if not transfer_group_id:
            raise ValidationError("Transferência sem transfer_group_id válido.")
        legs = list(
            self.db.scalars(
                select(Transaction).where(Transaction.transfer_group_id == transfer_group_id)
            ).all()
        )
        if len(legs) != 2:
            raise NotFoundError("Par de transferência não encontrado.")

        if "notes" in updates and updates["notes"] is not None:
            updates["notes"] = updates["notes"].strip() or None

        for leg in legs:
            for field, value in updates.items():
                setattr(leg, field, value)
        return legs

    def create_transfer(self, payload: TransferCreate) -> TransferRead:
        """Cria duas pernas pareadas (out/in) em uma única transação SQLite."""
        if payload.source_account_id == payload.destination_account_id:
            raise ValidationError("Conta de origem e destino devem ser diferentes.")

        self._validate_active_account(payload.source_account_id, label="Conta de origem")
        self._validate_active_account(payload.destination_account_id, label="Conta de destino")

        group_id = str(uuid4())
        clean_notes = payload.notes.strip() if payload.notes else None

        outgoing = Transaction(
            account_id=payload.source_account_id,
            category_id=None,
            type="transfer",
            direction="out",
            amount_cents=payload.amount_cents,
            occurred_on=payload.occurred_on,
            description=payload.description,
            notes=clean_notes,
            status=payload.status,
            transfer_group_id=group_id,
        )
        incoming = Transaction(
            account_id=payload.destination_account_id,
            category_id=None,
            type="transfer",
            direction="in",
            amount_cents=payload.amount_cents,
            occurred_on=payload.occurred_on,
            description=payload.description,
            notes=clean_notes,
            status=payload.status,
            transfer_group_id=group_id,
        )
        self.db.add_all([outgoing, incoming])
        self.db.commit()
        self.db.refresh(outgoing)
        self.db.refresh(incoming)
        hydrated = self._hydrate_transactions([outgoing, incoming])
        return TransferRead(
            transfer_group_id=group_id,
            outgoing=hydrated[0],
            incoming=hydrated[1],
        )

    def update_transfer(self, transfer_group_id: str, payload: TransferUpdate) -> TransferRead:
        """Atualiza contas e/ou campos compartilhados de uma transferência atômica."""
        legs = list(
            self.db.scalars(
                select(Transaction).where(Transaction.transfer_group_id == transfer_group_id)
            ).all()
        )
        if len(legs) != 2:
            raise NotFoundError("Transferência não encontrada.")

        outgoing = next((leg for leg in legs if leg.direction == "out"), None)
        incoming = next((leg for leg in legs if leg.direction == "in"), None)
        if outgoing is None or incoming is None:
            raise ValidationError("Par de transferência inconsistente no banco.")

        updates = payload.model_dump(exclude_unset=True)
        next_source = updates.pop("source_account_id", outgoing.account_id)
        next_dest = updates.pop("destination_account_id", incoming.account_id)
        if next_source == next_dest:
            raise ValidationError("Conta de origem e destino devem ser diferentes.")

        if next_source != outgoing.account_id:
            self._validate_active_account(next_source, label="Conta de origem")
            outgoing.account_id = next_source
        if next_dest != incoming.account_id:
            self._validate_active_account(next_dest, label="Conta de destino")
            incoming.account_id = next_dest

        if "notes" in updates and updates["notes"] is not None:
            updates["notes"] = updates["notes"].strip() or None
        for leg in (outgoing, incoming):
            for field, value in updates.items():
                setattr(leg, field, value)

        self.db.commit()
        self.db.refresh(outgoing)
        self.db.refresh(incoming)
        hydrated = self._hydrate_transactions([outgoing, incoming])
        return TransferRead(
            transfer_group_id=transfer_group_id,
            outgoing=hydrated[0],
            incoming=hydrated[1],
        )

    def delete_transaction(self, transaction_id: int) -> None:
        """Remove lançamento; se for transferência, exclui ambas as pernas atomicamente."""
        tx = get_or_404(self.db, Transaction, transaction_id, "Lançamento não encontrado.")
        if tx.type == "transfer" and tx.transfer_group_id:
            self.delete_transfer(tx.transfer_group_id)
            return
        self.db.delete(tx)
        self.db.commit()

    def delete_transfer(self, transfer_group_id: str) -> None:
        """Exclui as duas pernas de uma transferência pelo transfer_group_id."""
        legs = list(
            self.db.scalars(
                select(Transaction).where(Transaction.transfer_group_id == transfer_group_id)
            ).all()
        )
        if not legs:
            raise NotFoundError("Transferência não encontrada.")
        for leg in legs:
            self.db.delete(leg)
        self.db.commit()
