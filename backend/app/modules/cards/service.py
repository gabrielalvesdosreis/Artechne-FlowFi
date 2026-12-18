"""Serviço de negócio para cartões de crédito, faturas, parcelamentos e quitações."""

from __future__ import annotations

import calendar
import uuid
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, ValidationError
from app.modules.accounts.models import Account
from app.modules.cards.models import CardEntry, CardStatementPayment, CreditCard
from app.modules.cards.schemas import (
    CardEntryCreate,
    CardEntryRead,
    CardEntryUpdate,
    CardStatementCycle,
    CardStatementsOverviewRead,
    CreditCardCreate,
    CreditCardRead,
    CreditCardUpdate,
    DeleteEntryScope,
    OwnershipType,
    PayCardStatementRequest,
    StatementStatus,
)
from app.modules.categories.models import Category
from app.modules.transactions.models import Transaction
from app.modules.transactions.schemas import TransactionCreate
from app.modules.transactions.service import TransactionService
from app.shared.db_helpers import ensure_system_category, get_or_404


def add_months_ym(year: int, month: int, delta: int) -> tuple[int, int]:
    """Desloca ano e mês mantendo calendário válido."""
    total = (year * 12 + (month - 1)) + delta
    return total // 12, (total % 12) + 1


def format_ym(year: int, month: int) -> str:
    """Formata ano e mês no padrão AAAA-MM."""
    return f"{year:04d}-{month:02d}"


def parse_ym(raw: str) -> tuple[int, int]:
    """Valida e extrai ano e mês de string AAAA-MM."""
    parts = raw.split("-")
    if len(parts) != 2:
        raise ValidationError("Competência da fatura deve usar o formato AAAA-MM.")
    year, month = int(parts[0]), int(parts[1])
    if month < 1 or month > 12:
        raise ValidationError("Mês inválido na competência da fatura.")
    return year, month


def resolve_statement_month(ref_date: date, closing_day: int, due_day: int) -> str:
    """Calcula a fatura (mês de vencimento AAAA-MM) com base no dia de fechamento."""
    last_day = calendar.monthrange(ref_date.year, ref_date.month)[1]
    effective_closing = min(closing_day, last_day)
    if ref_date.day < effective_closing:
        closing_year, closing_month = ref_date.year, ref_date.month
    else:
        closing_year, closing_month = add_months_ym(ref_date.year, ref_date.month, 1)

    if closing_day > due_day:
        due_year, due_month = add_months_ym(closing_year, closing_month, 1)
    else:
        due_year, due_month = closing_year, closing_month
    return format_ym(due_year, due_month)


def resolve_cycle_dates(statement_month: str, closing_day: int, due_day: int) -> tuple[date, date]:
    """Retorna (data_fechamento, data_vencimento) para a competência AAAA-MM."""
    due_year, due_month = parse_ym(statement_month)
    due_last = calendar.monthrange(due_year, due_month)[1]
    due_on = date(due_year, due_month, min(due_day, due_last))

    if closing_day > due_day:
        closing_year, closing_month = add_months_ym(due_year, due_month, -1)
    else:
        closing_year, closing_month = due_year, due_month
    closing_last = calendar.monthrange(closing_year, closing_month)[1]
    closing_on = date(closing_year, closing_month, min(closing_day, closing_last))
    return closing_on, due_on


def split_installment_cents(
    *, amount_mode: str, amount_cents: int, installment_total: int
) -> tuple[int, list[int]]:
    """Calcula valor total e lista exata de parcelas sem perder 1 centavo no arredondamento."""
    if amount_mode == "installment":
        per_parcel = amount_cents
        total = per_parcel * installment_total
        return total, [per_parcel] * installment_total

    total = amount_cents
    base, remainder = divmod(total, installment_total)
    parcels = [base + (1 if idx < remainder else 0) for idx in range(installment_total)]
    return total, parcels


class CardService:
    """Orquestra cartões, compras parceladas, ciclos estilo Nubank e pagamento de faturas."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def _validate_account(self, account_id: int | None) -> Account | None:
        if account_id is None:
            return None
        acc = get_or_404(self.db, Account, account_id, "Conta não encontrada.")
        if acc.is_archived:
            raise ValidationError("Conta arquivada não pode ser vinculada ao cartão.")
        return acc

    def _validate_expense_category(
        self, category_id: int | None, *, required: bool = False
    ) -> Category | None:
        if category_id is None:
            if required:
                raise ValidationError("Selecione uma categoria de despesa para o lançamento.")
            return None
        cat = get_or_404(self.db, Category, category_id, "Categoria não encontrada.")
        if cat.is_archived:
            raise ValidationError("Categoria arquivada não pode ser usada.")
        if cat.kind != "expense":
            raise ValidationError("Lançamentos no cartão aceitam apenas categorias de despesa.")
        return cat

    def _get_card(self, card_id: int) -> CreditCard:
        return get_or_404(self.db, CreditCard, card_id, "Cartão de crédito não encontrado.")

    def _build_card_reads(
        self, cards: list[CreditCard], ref_today: date | None = None
    ) -> list[CreditCardRead]:
        if not cards:
            return []

        today = ref_today or date.today()
        card_ids = [c.id for c in cards]
        acc_ids = {c.default_account_id for c in cards if c.default_account_id is not None}

        acc_names = (
            {
                a.id: a.name
                for a in self.db.scalars(select(Account).where(Account.id.in_(acc_ids))).all()
            }
            if acc_ids
            else {}
        )
        all_entries = list(
            self.db.scalars(select(CardEntry).where(CardEntry.credit_card_id.in_(card_ids))).all()
        )
        all_payments = list(
            self.db.scalars(
                select(CardStatementPayment).where(CardStatementPayment.credit_card_id.in_(card_ids))
            ).all()
        )

        entries_by_card: dict[int, list[CardEntry]] = {}
        for entry in all_entries:
            entries_by_card.setdefault(entry.credit_card_id, []).append(entry)

        paid_by_card: dict[int, set[str]] = {}
        for payment in all_payments:
            paid_by_card.setdefault(payment.credit_card_id, set()).add(payment.statement_month)

        result: list[CreditCardRead] = []
        for card in cards:
            current_ym = resolve_statement_month(today, card.closing_day, card.due_day)
            entries = entries_by_card.get(card.id, [])
            paid_months = paid_by_card.get(card.id, set())

            current_total = 0
            current_unpaid = 0
            closed_unpaid = 0
            future_unpaid = 0
            for entry in entries:
                if entry.statement_month == current_ym:
                    current_total += entry.installment_amount_cents
                if entry.statement_month in paid_months:
                    continue
                if entry.statement_month < current_ym:
                    closed_unpaid += entry.installment_amount_cents
                elif entry.statement_month == current_ym:
                    current_unpaid += entry.installment_amount_cents
                else:
                    future_unpaid += entry.installment_amount_cents

            used_limit = closed_unpaid + current_unpaid + future_unpaid
            result.append(
                CreditCardRead(
                    id=card.id,
                    name=card.name,
                    ownership_type=card.ownership_type,  # type: ignore[arg-type]
                    color=card.color,
                    limit_cents=card.limit_cents,
                    closing_day=card.closing_day,
                    due_day=card.due_day,
                    default_account_id=card.default_account_id,
                    default_account_name=acc_names.get(card.default_account_id)
                    if card.default_account_id
                    else None,
                    is_archived=card.is_archived,
                    notes=card.notes,
                    current_statement_month=current_ym,
                    current_statement_cents=current_total,
                    closed_unpaid_cents=closed_unpaid,
                    future_installments_cents=future_unpaid,
                    used_limit_cents=used_limit,
                    available_limit_cents=card.limit_cents - used_limit,
                    created_at=card.created_at,
                    updated_at=card.updated_at,
                )
            )
        return result

    def _build_card_read(self, card: CreditCard, ref_today: date | None = None) -> CreditCardRead:
        return self._build_card_reads([card], ref_today=ref_today)[0]

    def get_cards_statement_totals(
        self, card_ids: list[int], months: list[str]
    ) -> dict[int, dict[str, int]]:
        """Agrega totais de faturas por cartão e competência em uma única query SQL."""
        if not card_ids or not months:
            return {}
        rows = self.db.execute(
            select(
                CardEntry.credit_card_id,
                CardEntry.statement_month,
                func.coalesce(func.sum(CardEntry.installment_amount_cents), 0),
            )
            .where(
                CardEntry.credit_card_id.in_(card_ids),
                CardEntry.statement_month.in_(months),
            )
            .group_by(CardEntry.credit_card_id, CardEntry.statement_month)
        ).all()
        totals: dict[int, dict[str, int]] = {}
        for cid, ym, total_cents in rows:
            totals.setdefault(int(cid), {})[str(ym)] = int(total_cents or 0)
        return totals

    def list_cards(
        self,
        *,
        include_archived: bool = False,
        ownership_type: OwnershipType | None = None,
    ) -> list[CreditCardRead]:
        """Lista cartões cadastrados com limite utilizado e fatura atual em consulta em lote."""
        stmt = select(CreditCard).order_by(CreditCard.is_archived.asc(), CreditCard.name.asc())
        if not include_archived:
            stmt = stmt.where(CreditCard.is_archived.is_(False))
        if ownership_type is not None:
            stmt = stmt.where(CreditCard.ownership_type == ownership_type)
        rows = list(self.db.scalars(stmt).all())
        return self._build_card_reads(rows)

    def create_card(self, payload: CreditCardCreate) -> CreditCardRead:
        """Cria um cartão de crédito validando duplicidade de nome ativo e conta padrão."""
        self._validate_account(payload.default_account_id)
        dup = self.db.scalars(
            select(CreditCard).where(CreditCard.name.ilike(payload.name))
        ).first()
        if dup is not None:
            raise ConflictError(f"Já existe um cartão com o nome '{payload.name}'.")

        card = CreditCard(
            name=payload.name,
            ownership_type=payload.ownership_type,
            color=payload.color,
            limit_cents=payload.limit_cents,
            closing_day=payload.closing_day,
            due_day=payload.due_day,
            default_account_id=payload.default_account_id,
            notes=payload.notes,
        )
        self.db.add(card)
        self.db.commit()
        self.db.refresh(card)
        return self._build_card_read(card)

    def update_card(self, card_id: int, payload: CreditCardUpdate) -> CreditCardRead:
        """Atualiza configurações de fechamento, vencimento, limite ou cor do cartão."""
        card = self._get_card(card_id)
        data = payload.model_dump(exclude_unset=True)
        if "default_account_id" in data:
            self._validate_account(data["default_account_id"])
        if "name" in data and data["name"]:
            dup = self.db.scalars(
                select(CreditCard).where(
                    CreditCard.name.ilike(data["name"]), CreditCard.id != card_id
                )
            ).first()
            if dup is not None:
                raise ConflictError(f"Já existe outro cartão chamado '{data['name']}'.")
        for field, value in data.items():
            setattr(card, field, value)
        self.db.commit()
        self.db.refresh(card)
        return self._build_card_read(card)

    def delete_card(self, card_id: int) -> None:
        """Exclui cartão sem lançamentos/pagamentos ou recomenda arquivamento."""
        card = self._get_card(card_id)
        has_entries = self.db.scalars(
            select(CardEntry.id).where(CardEntry.credit_card_id == card_id).limit(1)
        ).first()
        has_payments = self.db.scalars(
            select(CardStatementPayment.id)
            .where(CardStatementPayment.credit_card_id == card_id)
            .limit(1)
        ).first()
        if has_entries or has_payments:
            raise ConflictError(
                "Cartão possui compras ou faturas pagas registradas. Arquive-o em vez de excluir."
            )
        self.db.delete(card)
        self.db.commit()

    def _hydrate_entries(
        self, card: CreditCard, rows: list[CardEntry], paid_months: set[str]
    ) -> list[CardEntryRead]:
        if not rows:
            return []
        cat_ids = {r.category_id for r in rows if r.category_id is not None}
        categories = (
            {
                c.id: c
                for c in self.db.scalars(select(Category).where(Category.id.in_(cat_ids))).all()
            }
            if cat_ids
            else {}
        )
        result: list[CardEntryRead] = []
        for row in rows:
            cat = categories.get(row.category_id) if row.category_id else None
            result.append(
                CardEntryRead(
                    id=row.id,
                    credit_card_id=card.id,
                    credit_card_name=card.name,
                    credit_card_color=card.color,
                    category_id=row.category_id,
                    category_name=cat.name if cat else None,
                    category_color=cat.color if cat else None,
                    commitment_id=row.commitment_id,
                    description=row.description,
                    total_purchase_cents=row.total_purchase_cents,
                    installment_amount_cents=row.installment_amount_cents,
                    installment_number=row.installment_number,
                    installment_total=row.installment_total,
                    installment_group_id=row.installment_group_id,
                    purchased_on=row.purchased_on,
                    statement_month=row.statement_month,
                    statement_is_paid=row.statement_month in paid_months,
                    notes=row.notes,
                    created_at=row.created_at,
                    updated_at=row.updated_at,
                )
            )
        return result

    def create_entry(self, card_id: int, payload: CardEntryCreate) -> list[CardEntryRead]:
        """Registra compra à vista ou parcelada em Nx distribuindo centavos com exatidão."""
        card = self._get_card(card_id)
        if card.is_archived:
            raise ValidationError("Não é possível lançar compras em um cartão arquivado.")
        self._validate_expense_category(payload.category_id, required=True)

        first_month = payload.statement_month or resolve_statement_month(
            payload.purchased_on, card.closing_day, card.due_day
        )
        start_year, start_month = parse_ym(first_month)

        total_cents, parcels = split_installment_cents(
            amount_mode=payload.amount_mode,
            amount_cents=payload.amount_cents,
            installment_total=payload.installment_total,
        )

        # Impede inclusão de nova despesa em ciclo cuja fatura já foi quitada.
        target_months = {
            format_ym(*add_months_ym(start_year, start_month, idx))
            for idx in range(payload.installment_total)
        }
        already_paid = self.db.scalars(
            select(CardStatementPayment.statement_month).where(
                CardStatementPayment.credit_card_id == card.id,
                CardStatementPayment.statement_month.in_(target_months),
            )
        ).first()
        if already_paid is not None:
            raise ConflictError(
                f"A fatura {already_paid} deste cartão já está paga; "
                "estorne o pagamento ou ajuste a 1ª fatura."
            )

        group_id = str(uuid.uuid4())
        created: list[CardEntry] = []
        for idx, parcel_cents in enumerate(parcels):
            my, mm = add_months_ym(start_year, start_month, idx)
            entry = CardEntry(
                credit_card_id=card.id,
                category_id=payload.category_id,
                commitment_id=payload.commitment_id,
                description=payload.description,
                total_purchase_cents=total_cents,
                installment_amount_cents=parcel_cents,
                installment_number=idx + 1,
                installment_total=payload.installment_total,
                installment_group_id=group_id,
                purchased_on=payload.purchased_on,
                statement_month=format_ym(my, mm),
                notes=payload.notes,
            )
            self.db.add(entry)
            created.append(entry)

        self.db.commit()
        for row in created:
            self.db.refresh(row)
        return self._hydrate_entries(card, created, set())

    def update_entry(self, entry_id: int, payload: CardEntryUpdate) -> CardEntryRead:
        """Ajusta uma parcela ou lançamento de fatura em aberto."""
        entry = get_or_404(self.db, CardEntry, entry_id, "Lançamento no cartão não encontrado.")
        card = self._get_card(entry.credit_card_id)

        paid = self.db.scalars(
            select(CardStatementPayment.id).where(
                CardStatementPayment.credit_card_id == card.id,
                CardStatementPayment.statement_month == entry.statement_month,
            )
        ).first()
        if paid is not None:
            raise ConflictError("Não é possível editar itens de uma fatura já paga.")

        data = payload.model_dump(exclude_unset=True)
        if "category_id" in data:
            self._validate_expense_category(data["category_id"], required=True)
        if "statement_month" in data and data["statement_month"]:
            paid_dest = self.db.scalars(
                select(CardStatementPayment.id).where(
                    CardStatementPayment.credit_card_id == card.id,
                    CardStatementPayment.statement_month == data["statement_month"],
                )
            ).first()
            if paid_dest is not None:
                raise ConflictError("A fatura de destino já está quitada.")

        for field, value in data.items():
            setattr(entry, field, value)
        self.db.commit()
        self.db.refresh(entry)
        return self._hydrate_entries(card, [entry], set())[0]

    def delete_entry(self, entry_id: int, scope: DeleteEntryScope = "single") -> None:
        """Remove uma parcela isolada ou todo o parcelamento vinculado."""
        entry = get_or_404(self.db, CardEntry, entry_id, "Lançamento no cartão não encontrado.")
        targets = (
            list(
                self.db.scalars(
                    select(CardEntry).where(
                        CardEntry.installment_group_id == entry.installment_group_id
                    )
                ).all()
            )
            if scope == "group"
            else [entry]
        )

        months = {t.statement_month for t in targets}
        paid_month = self.db.scalars(
            select(CardStatementPayment.statement_month).where(
                CardStatementPayment.credit_card_id == entry.credit_card_id,
                CardStatementPayment.statement_month.in_(months),
            )
        ).first()
        if paid_month is not None:
            raise ConflictError(
                f"A fatura {paid_month} já está quitada; estorne o pagamento antes de excluir."
            )

        for target in targets:
            self.db.delete(target)
        self.db.commit()

    def get_statements_overview(
        self,
        card_id: int,
        *,
        selected_month: str | None = None,
        months_past: int = 2,
        months_future: int = 10,
        ref_today: date | None = None,
    ) -> CardStatementsOverviewRead:
        """Constrói timeline de ciclos estilo Nubank e itens da fatura selecionada."""
        card = self._get_card(card_id)
        today = ref_today or date.today()
        card_read = self._build_card_read(card, ref_today=today)
        current_ym = card_read.current_statement_month
        active_ym = selected_month or current_ym
        parse_ym(active_ym)

        entries = list(
            self.db.scalars(
                select(CardEntry)
                .where(CardEntry.credit_card_id == card.id)
                .order_by(CardEntry.purchased_on.desc(), CardEntry.id.desc())
            ).all()
        )
        payments = list(
            self.db.scalars(
                select(CardStatementPayment).where(CardStatementPayment.credit_card_id == card.id)
            ).all()
        )
        payment_map = {p.statement_month: p for p in payments}
        paid_months = set(payment_map.keys())

        acc_ids = {p.account_id for p in payments}
        acc_names = (
            {
                a.id: a.name
                for a in self.db.scalars(select(Account).where(Account.id.in_(acc_ids))).all()
            }
            if acc_ids
            else {}
        )

        # Monta janela contínua de ciclos e garante presença do mês e faturas existentes.
        cur_y, cur_m = parse_ym(current_ym)
        timeline_months = {
            format_ym(*add_months_ym(cur_y, cur_m, offset))
            for offset in range(-max(0, months_past), max(1, months_future) + 1)
        }
        timeline_months.add(active_ym)
        timeline_months.update(e.statement_month for e in entries)
        timeline_months.update(paid_months)

        entries_by_month: dict[str, list[CardEntry]] = {}
        for entry in entries:
            entries_by_month.setdefault(entry.statement_month, []).append(entry)

        cycles: list[CardStatementCycle] = []
        for ym in sorted(timeline_months):
            closing_on, due_on = resolve_cycle_dates(ym, card.closing_day, card.due_day)
            month_items = entries_by_month.get(ym, [])
            total_cents = sum(i.installment_amount_cents for i in month_items)
            installments_cents = sum(
                i.installment_amount_cents for i in month_items if i.installment_total > 1
            )
            single_cents = total_cents - installments_cents
            payment = payment_map.get(ym)

            status: StatementStatus
            if payment is not None:
                status = "paid"
            elif ym < current_ym:
                status = "closed_unpaid" if total_cents > 0 else "paid"
            elif ym == current_ym:
                status = "open"
            else:
                status = "future"

            cycles.append(
                CardStatementCycle(
                    statement_month=ym,
                    closing_on=closing_on,
                    due_on=due_on,
                    total_cents=total_cents,
                    installments_cents=installments_cents,
                    single_purchases_cents=single_cents,
                    status=status,
                    paid_amount_cents=payment.amount_cents if payment else 0,
                    paid_on=payment.paid_on if payment else None,
                    payment_transaction_id=payment.transaction_id if payment else None,
                    payment_account_id=payment.account_id if payment else None,
                    payment_account_name=acc_names.get(payment.account_id) if payment else None,
                )
            )

        selected_cycle = next(c for c in cycles if c.statement_month == active_ym)
        selected_entries = self._hydrate_entries(
            card, entries_by_month.get(active_ym, []), paid_months
        )
        return CardStatementsOverviewRead(
            card=card_read,
            selected_month=active_ym,
            cycles=cycles,
            selected_cycle=selected_cycle,
            entries=selected_entries,
        )

    def pay_statement(
        self, card_id: int, statement_month: str, payload: PayCardStatementRequest
    ) -> CardStatementsOverviewRead:
        """Registra pagamento da fatura debitando a conta corrente uma única vez."""
        card = self._get_card(card_id)
        parse_ym(statement_month)

        existing = self.db.scalars(
            select(CardStatementPayment).where(
                CardStatementPayment.credit_card_id == card.id,
                CardStatementPayment.statement_month == statement_month,
            )
        ).first()
        if existing is not None:
            raise ConflictError(f"A fatura {statement_month} de '{card.name}' já está paga.")

        account_id = payload.account_id or card.default_account_id
        if account_id is None:
            raise ValidationError("Selecione a conta bancária que pagará esta fatura.")
        self._validate_account(account_id)
        category_id = payload.category_id
        if category_id is not None:
            self._validate_expense_category(category_id)
        else:
            category_id = ensure_system_category(
                self.db,
                name="Pagamento de Fatura",
                kind="expense",
                color=card.color,
            ).id

        entries_sum = sum(
            self.db.scalars(
                select(CardEntry.installment_amount_cents).where(
                    CardEntry.credit_card_id == card.id,
                    CardEntry.statement_month == statement_month,
                )
            ).all()
        )
        amount_cents = payload.amount_cents or entries_sum
        if amount_cents <= 0:
            raise ValidationError("Não há valor em aberto nesta fatura para pagar.")

        paid_on = payload.paid_on or date.today()
        tx_service = TransactionService(self.db)
        tx = tx_service.create_transaction(
            TransactionCreate(
                account_id=account_id,
                category_id=category_id,
                type="expense",
                amount_cents=amount_cents,
                occurred_on=paid_on,
                description=f"Pagamento fatura {card.name} ({statement_month})",
                notes=payload.notes,
                status="settled",
            )
        )

        payment = CardStatementPayment(
            credit_card_id=card.id,
            statement_month=statement_month,
            amount_cents=amount_cents,
            paid_on=paid_on,
            account_id=account_id,
            transaction_id=tx.id,
            notes=payload.notes,
        )
        self.db.add(payment)
        self.db.commit()
        return self.get_statements_overview(card.id, selected_month=statement_month)

    def unpay_statement(self, card_id: int, statement_month: str) -> CardStatementsOverviewRead:
        """Estorna quitação da fatura e exclui a transação bancária vinculada."""
        card = self._get_card(card_id)
        payment = self.db.scalars(
            select(CardStatementPayment).where(
                CardStatementPayment.credit_card_id == card.id,
                CardStatementPayment.statement_month == statement_month,
            )
        ).first()
        if payment is None:
            raise ValidationError("Esta fatura ainda não possui pagamento registrado.")

        tx_id = payment.transaction_id
        self.db.delete(payment)
        self.db.flush()
        if tx_id is not None:
            tx = self.db.get(Transaction, tx_id)
            if tx is not None:
                self.db.delete(tx)
        self.db.commit()
        return self.get_statements_overview(card.id, selected_month=statement_month)
