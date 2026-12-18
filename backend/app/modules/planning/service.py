"""Serviços de negócio para salário, faturamentos externos, gastos mensais e projeções."""

from __future__ import annotations

import calendar
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, ValidationError
from app.modules.accounts.models import Account
from app.modules.accounts.service import AccountService
from app.modules.cards.models import CardEntry, CardStatementPayment, CreditCard
from app.modules.cards.schemas import CardEntryCreate
from app.modules.cards.service import CardService
from app.modules.categories.models import Category
from app.modules.planning.models import ExternalRevenue, MonthlyCommitment, SalaryProfile
from app.modules.planning.schemas import (
    AllocationSlice,
    ExternalRevenueCreate,
    ExternalRevenueRead,
    ExternalRevenueUpdate,
    MonthlyCommitmentCreate,
    MonthlyCommitmentRead,
    MonthlyCommitmentUpdate,
    MonthlyForecastPoint,
    PlanningOverviewRead,
    ReceiveRevenueRequest,
    ReceiveSalaryRequest,
    SalaryProfileRead,
    SalaryProfileUpsert,
    SettleCommitmentRequest,
)
from app.modules.transactions.models import Transaction
from app.modules.transactions.schemas import TransactionCreate
from app.modules.transactions.service import TransactionService
from app.shared.db_helpers import ensure_system_category, get_or_404


def resolve_payday_on(
    year: int,
    month: int,
    rule: str,
    value: int | None,
    explicit_date: date | None,
) -> date | None:
    """Resolve a data esperada do pagamento para o mês informado."""
    if rule == "manual":
        return explicit_date
    last_day = calendar.monthrange(year, month)[1]
    if rule == "fixed_day" and value is not None:
        return date(year, month, min(value, last_day))
    if rule == "business_day" and value is not None:
        biz_count = 0
        for day_num in range(1, last_day + 1):
            candidate = date(year, month, day_num)
            if candidate.weekday() < 5:
                biz_count += 1
                if biz_count == value:
                    return candidate
        return date(year, month, last_day)
    return explicit_date


def _add_months(year: int, month: int, delta: int) -> tuple[int, int]:
    total = (year * 12 + (month - 1)) + delta
    return total // 12, (total % 12) + 1


def _parse_billing_month(raw: str | None) -> tuple[int, int, str]:
    if raw is None:
        today = date.today()
        return today.year, today.month, today.strftime("%Y-%m")
    parts = raw.split("-")
    if len(parts) != 2:
        raise ValidationError("Mês de referência deve usar o formato AAAA-MM.")
    year, month = int(parts[0]), int(parts[1])
    if month < 1 or month > 12:
        raise ValidationError("Mês inválido no filtro AAAA-MM.")
    return year, month, f"{year:04d}-{month:02d}"


class PlanningService:
    """Orquestra planejamento de salário, faturamentos, gastos recorrentes e previsões."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def _validate_account(self, account_id: int) -> Account:
        acc = get_or_404(self.db, Account, account_id, "Conta não encontrada.")
        if acc.is_archived:
            raise ValidationError("Conta arquivada não pode ser vinculada ao planejamento.")
        return acc

    def _validate_category(
        self,
        category_id: int | None,
        expected_kind: str,
        *,
        required: bool = False,
    ) -> Category | None:
        if category_id is None:
            if required:
                raise ValidationError("Selecione uma categoria para continuar.")
            return None
        cat = get_or_404(self.db, Category, category_id, "Categoria não encontrada.")
        if cat.is_archived:
            raise ValidationError("Categoria arquivada não pode ser usada.")
        if cat.kind != expected_kind:
            raise ValidationError(
                f"A categoria selecionada deve ser do tipo '{expected_kind}'."
            )
        return cat

    def _validate_credit_card(self, card_id: int | None) -> CreditCard | None:
        if card_id is None:
            return None
        card = get_or_404(self.db, CreditCard, card_id, "Cartão de crédito não encontrado.")
        if card.is_archived:
            raise ValidationError("Cartão arquivado não pode ser vinculado ao planejamento.")
        return card

    def _hydrate_salary(
        self, salary: SalaryProfile, ref_year: int | None = None, ref_month: int | None = None
    ) -> SalaryProfileRead:
        today = date.today()
        y = ref_year or today.year
        m = ref_month or today.month
        acc = self.db.get(Account, salary.target_account_id)
        resolved = resolve_payday_on(
            y,
            m,
            salary.payday_rule,
            salary.payday_value,
            salary.next_payday_on,
        )
        return SalaryProfileRead(
            id=salary.id,
            name=salary.name,
            amount_cents=salary.amount_cents,
            payday_rule=salary.payday_rule,  # type: ignore[arg-type]
            payday_value=salary.payday_value,
            next_payday_on=salary.next_payday_on,
            resolved_payday_on=resolved,
            target_account_id=salary.target_account_id,
            target_account_name=acc.name if acc else None,
            reserve_strategy=salary.reserve_strategy,  # type: ignore[arg-type]
            reserve_value=salary.reserve_value,
            safety_buffer_cents=salary.safety_buffer_cents,
            is_active=salary.is_active,
            created_at=salary.created_at,
            updated_at=salary.updated_at,
        )

    def get_active_salary(
        self, ref_year: int | None = None, ref_month: int | None = None
    ) -> SalaryProfileRead | None:
        """Retorna o perfil de salário ativo mais recente, se existir."""
        row = self.db.scalars(
            select(SalaryProfile)
            .where(SalaryProfile.is_active.is_(True))
            .order_by(SalaryProfile.id.desc())
            .limit(1)
        ).first()
        if row is None:
            return None
        return self._hydrate_salary(row, ref_year, ref_month)

    def upsert_salary(self, payload: SalaryProfileUpsert) -> SalaryProfileRead:
        """Cria ou atualiza o perfil principal de salário mantendo unicidade do ativo."""
        self._validate_account(payload.target_account_id)
        existing = self.db.scalars(
            select(SalaryProfile).order_by(SalaryProfile.id.desc()).limit(1)
        ).first()
        if existing is None:
            existing = SalaryProfile(
                name=payload.name,
                amount_cents=payload.amount_cents,
                payday_rule=payload.payday_rule,
                payday_value=payload.payday_value if payload.payday_rule != "manual" else None,
                next_payday_on=payload.next_payday_on,
                target_account_id=payload.target_account_id,
                reserve_strategy=payload.reserve_strategy,
                reserve_value=payload.reserve_value,
                safety_buffer_cents=payload.safety_buffer_cents,
                is_active=payload.is_active,
            )
            self.db.add(existing)
        else:
            existing.name = payload.name
            existing.amount_cents = payload.amount_cents
            existing.payday_rule = payload.payday_rule
            existing.payday_value = (
                payload.payday_value if payload.payday_rule != "manual" else None
            )
            existing.next_payday_on = payload.next_payday_on
            existing.target_account_id = payload.target_account_id
            existing.reserve_strategy = payload.reserve_strategy
            existing.reserve_value = payload.reserve_value
            existing.safety_buffer_cents = payload.safety_buffer_cents
            existing.is_active = payload.is_active

        self.db.commit()
        self.db.refresh(existing)
        return self._hydrate_salary(existing)

    def receive_salary(self, payload: ReceiveSalaryRequest) -> dict[str, int | str]:
        """Registra entrada real do salário como lançamento efetivado na conta escolhida."""
        salary = self.db.scalars(
            select(SalaryProfile)
            .where(SalaryProfile.is_active.is_(True))
            .order_by(SalaryProfile.id.desc())
            .limit(1)
        ).first()
        if salary is None:
            raise ValidationError("Cadastre seu salário antes de registrar o recebimento.")

        received_date = payload.received_on or date.today()
        amount = payload.amount_cents or salary.amount_cents
        account_id = payload.account_id or salary.target_account_id
        self._validate_account(account_id)
        category_id = payload.category_id
        if category_id is not None:
            self._validate_category(category_id, "income")
        else:
            category_id = ensure_system_category(
                self.db,
                name="Salário",
                kind="income",
                color="#157A4B",
            ).id

        tx_service = TransactionService(self.db)
        tx = tx_service.create_transaction(
            TransactionCreate(
                account_id=account_id,
                category_id=category_id,
                type="income",
                amount_cents=amount,
                occurred_on=received_date,
                description=payload.description or salary.name,
                status="settled",
            )
        )
        return {
            "transaction_id": tx.id,
            "amount_cents": tx.amount_cents,
            "occurred_on": tx.occurred_on.isoformat(),
        }

    def _hydrate_revenues(self, rows: list[ExternalRevenue]) -> list[ExternalRevenueRead]:
        if not rows:
            return []
        acc_ids = {r.account_id for r in rows}
        cat_ids = {r.category_id for r in rows if r.category_id is not None}
        accounts = {
            a.id: a.name for a in self.db.scalars(select(Account).where(Account.id.in_(acc_ids)))
        }
        categories = (
            {
                c.id: c.name
                for c in self.db.scalars(select(Category).where(Category.id.in_(cat_ids)))
            }
            if cat_ids
            else {}
        )
        return [
            ExternalRevenueRead(
                id=r.id,
                description=r.description,
                client_name=r.client_name,
                amount_cents=r.amount_cents,
                expected_on=r.expected_on,
                received_on=r.received_on,
                status=r.status,  # type: ignore[arg-type]
                account_id=r.account_id,
                account_name=accounts.get(r.account_id),
                category_id=r.category_id,
                category_name=categories.get(r.category_id) if r.category_id else None,
                transaction_id=r.transaction_id,
                notes=r.notes,
                created_at=r.created_at,
                updated_at=r.updated_at,
            )
            for r in rows
        ]

    def list_revenues(self) -> list[ExternalRevenueRead]:
        """Lista faturamentos externos ordenados pelos mais recentes/próximos."""
        rows = list(
            self.db.scalars(
                select(ExternalRevenue).order_by(
                    ExternalRevenue.expected_on.desc(), ExternalRevenue.id.desc()
                )
            ).all()
        )
        return self._hydrate_revenues(rows)

    def create_revenue(self, payload: ExternalRevenueCreate) -> ExternalRevenueRead:
        """Cria um lançamento de faturamento externo."""
        self._validate_account(payload.account_id)
        self._validate_category(payload.category_id, "income", required=True)
        row = ExternalRevenue(
            description=payload.description,
            client_name=payload.client_name.strip() if payload.client_name else None,
            amount_cents=payload.amount_cents,
            expected_on=payload.expected_on,
            received_on=payload.received_on,
            status=payload.status,
            account_id=payload.account_id,
            category_id=payload.category_id,
            notes=payload.notes,
        )
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return self._hydrate_revenues([row])[0]

    def _get_revenue(self, revenue_id: int) -> ExternalRevenue:
        return get_or_404(
            self.db,
            ExternalRevenue,
            revenue_id,
            "Faturamento externo não encontrado.",
        )

    def update_revenue(
        self, revenue_id: int, payload: ExternalRevenueUpdate
    ) -> ExternalRevenueRead:
        """Atualiza dados de um faturamento externo."""
        row = self._get_revenue(revenue_id)
        data = payload.model_dump(exclude_unset=True)
        if "account_id" in data:
            self._validate_account(int(data["account_id"]))
        if "category_id" in data:
            self._validate_category(data["category_id"], "income", required=True)
        for field, value in data.items():
            setattr(row, field, value)
        self.db.commit()
        self.db.refresh(row)
        return self._hydrate_revenues([row])[0]

    def receive_revenue(
        self, revenue_id: int, payload: ReceiveRevenueRequest
    ) -> ExternalRevenueRead:
        """Marca faturamento externo como recebido e gera receita efetivada em conta."""
        row = self._get_revenue(revenue_id)
        if row.transaction_id is not None:
            raise ConflictError("Este faturamento já foi baixado no caixa.")

        account_id = payload.account_id or row.account_id
        category_id = payload.category_id if payload.category_id is not None else row.category_id
        received_date = payload.received_on or date.today()
        self._validate_account(account_id)
        if category_id is not None:
            self._validate_category(category_id, "income")
        else:
            category_id = ensure_system_category(
                self.db, name="Outros", kind="income", color="#157A4B"
            ).id

        tx_service = TransactionService(self.db)
        desc = f"{row.description} ({row.client_name})" if row.client_name else row.description
        tx = tx_service.create_transaction(
            TransactionCreate(
                account_id=account_id,
                category_id=category_id,
                type="income",
                amount_cents=row.amount_cents,
                occurred_on=received_date,
                description=desc[:255],
                notes=row.notes,
                status="settled",
            )
        )
        row.status = "received"
        row.received_on = received_date
        row.account_id = account_id
        row.category_id = category_id
        row.transaction_id = tx.id
        self.db.commit()
        self.db.refresh(row)
        return self._hydrate_revenues([row])[0]

    def delete_revenue(self, revenue_id: int) -> None:
        """Remove faturamento externo sem apagar histórico bancário já efetivado."""
        row = self._get_revenue(revenue_id)
        self.db.delete(row)
        self.db.commit()

    def _hydrate_commitments(
        self, rows: list[MonthlyCommitment], billing_month: str
    ) -> list[MonthlyCommitmentRead]:
        if not rows:
            return []
        acc_ids = {r.account_id for r in rows if r.account_id is not None}
        cat_ids = {r.category_id for r in rows if r.category_id is not None}
        card_ids = {r.credit_card_id for r in rows if r.credit_card_id is not None}
        row_ids = [r.id for r in rows]

        accounts = (
            {a.id: a.name for a in self.db.scalars(select(Account).where(Account.id.in_(acc_ids)))}
            if acc_ids
            else {}
        )
        categories = (
            {
                c.id: c.name
                for c in self.db.scalars(select(Category).where(Category.id.in_(cat_ids)))
            }
            if cat_ids
            else {}
        )
        cards = (
            {
                cc.id: cc.name
                for cc in self.db.scalars(select(CreditCard).where(CreditCard.id.in_(card_ids)))
            }
            if card_ids
            else {}
        )
        settled_tx_rows = self.db.execute(
            select(Transaction.commitment_id, Transaction.id).where(
                Transaction.commitment_id.in_(row_ids),
                Transaction.billing_month == billing_month,
            )
        ).all()
        settled_tx_map = {int(cid): int(tx_id) for cid, tx_id in settled_tx_rows if cid is not None}

        settled_card_rows = self.db.execute(
            select(CardEntry.commitment_id, CardEntry.id).where(
                CardEntry.commitment_id.in_(row_ids),
                CardEntry.statement_month == billing_month,
            )
        ).all()
        settled_card_map = {
            int(cid): int(entry_id) for cid, entry_id in settled_card_rows if cid is not None
        }

        return [
            MonthlyCommitmentRead(
                id=r.id,
                description=r.description,
                category_id=r.category_id,
                category_name=categories.get(r.category_id) if r.category_id else None,
                amount_cents=r.amount_cents,
                due_day=r.due_day,
                payment_method=r.payment_method,  # type: ignore[arg-type]
                expense_nature=r.expense_nature,  # type: ignore[arg-type]
                account_id=r.account_id,
                account_name=accounts.get(r.account_id) if r.account_id else None,
                credit_card_id=r.credit_card_id,
                credit_card_name=cards.get(r.credit_card_id) if r.credit_card_id else None,
                card_label=r.card_label,
                color=r.color,
                is_active=r.is_active,
                notes=r.notes,
                settled_current_month=(r.id in settled_tx_map) or (r.id in settled_card_map),
                current_month_tx_id=settled_tx_map.get(r.id),
                current_month_card_entry_id=settled_card_map.get(r.id),
                created_at=r.created_at,
                updated_at=r.updated_at,
            )
            for r in rows
        ]

    def list_commitments(
        self, *, include_inactive: bool = False, billing_month: str | None = None
    ) -> list[MonthlyCommitmentRead]:
        """Lista gastos mensais ordenados por dia do desconto/vencimento."""
        _, _, month_str = _parse_billing_month(billing_month)
        stmt = select(MonthlyCommitment).order_by(
            MonthlyCommitment.due_day.asc(), MonthlyCommitment.id.asc()
        )
        if not include_inactive:
            stmt = stmt.where(MonthlyCommitment.is_active.is_(True))
        rows = list(self.db.scalars(stmt).all())
        return self._hydrate_commitments(rows, month_str)

    def create_commitment(self, payload: MonthlyCommitmentCreate) -> MonthlyCommitmentRead:
        """Cria um gasto mensal (conta fixa, variável ou previsão de cartão)."""
        if payload.account_id is not None:
            self._validate_account(payload.account_id)
        linked_card = (
            self._validate_credit_card(payload.credit_card_id)
            if payload.payment_method == "credit_card"
            else None
        )
        self._validate_category(payload.category_id, "expense", required=True)
        card_label = payload.card_label.strip() if payload.card_label else None
        if linked_card and not card_label:
            card_label = linked_card.name
        row = MonthlyCommitment(
            description=payload.description,
            category_id=payload.category_id,
            amount_cents=payload.amount_cents,
            due_day=payload.due_day,
            payment_method=payload.payment_method,
            expense_nature=payload.expense_nature,
            account_id=payload.account_id,
            credit_card_id=linked_card.id if linked_card else None,
            card_label=card_label,
            color=payload.color,
            is_active=payload.is_active,
            notes=payload.notes,
        )
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        _, _, month_str = _parse_billing_month(None)
        return self._hydrate_commitments([row], month_str)[0]

    def update_commitment(
        self, commitment_id: int, payload: MonthlyCommitmentUpdate
    ) -> MonthlyCommitmentRead:
        """Atualiza valor, vencimento, meio de pagamento ou cor de um gasto mensal."""
        row = get_or_404(self.db, MonthlyCommitment, commitment_id, "Gasto mensal não encontrado.")
        data = payload.model_dump(exclude_unset=True)
        if data.get("account_id") is not None:
            self._validate_account(int(data["account_id"]))
        if data.get("credit_card_id") is not None:
            card = self._validate_credit_card(int(data["credit_card_id"]))
            if card and "card_label" not in data and not row.card_label:
                data["card_label"] = card.name
        if data.get("payment_method") == "boleto_debit":
            data["credit_card_id"] = None
        if "category_id" in data:
            self._validate_category(data["category_id"], "expense", required=True)
        for field, value in data.items():
            if field == "card_label" and isinstance(value, str):
                value = value.strip() or None
            setattr(row, field, value)
        self.db.commit()
        self.db.refresh(row)
        _, _, month_str = _parse_billing_month(None)
        return self._hydrate_commitments([row], month_str)[0]

    def settle_commitment(
        self, commitment_id: int, payload: SettleCommitmentRequest
    ) -> MonthlyCommitmentRead:
        """Efetiva o pagamento do gasto mensal (conta ou fatura do cartão) sem duplicar no mês."""
        row = get_or_404(self.db, MonthlyCommitment, commitment_id, "Gasto mensal não encontrado.")
        _, _, month_str = _parse_billing_month(payload.billing_month)

        already_tx = self.db.scalars(
            select(Transaction.id).where(
                Transaction.commitment_id == row.id,
                Transaction.billing_month == month_str,
            )
        ).first()
        already_card = self.db.scalars(
            select(CardEntry.id).where(
                CardEntry.commitment_id == row.id,
                CardEntry.statement_month == month_str,
            )
        ).first()
        if already_tx is not None or already_card is not None:
            raise ConflictError(f"Este gasto já foi efetivado na competência {month_str}.")

        occurred = payload.occurred_on or date.today()
        amount = payload.amount_cents or row.amount_cents
        target_card_id = (
            payload.credit_card_id or row.credit_card_id
            if row.payment_method == "credit_card" and payload.account_id is None
            else payload.credit_card_id
        )

        commitment_category_id = (
            row.category_id
            if row.category_id is not None
            else ensure_system_category(
                self.db, name="Outros", kind="expense", color=row.color or "#596070"
            ).id
        )

        if target_card_id is not None:
            self._validate_credit_card(target_card_id)
            CardService(self.db).create_entry(
                target_card_id,
                CardEntryCreate(
                    description=row.description,
                    category_id=commitment_category_id,
                    amount_mode="total",
                    amount_cents=amount,
                    installment_total=1,
                    purchased_on=occurred,
                    statement_month=month_str,
                    commitment_id=row.id,
                    notes=row.notes,
                ),
            )
            return self._hydrate_commitments([row], month_str)[0]

        account_id = payload.account_id or row.account_id
        if account_id is None:
            salary = self.get_active_salary()
            account_id = salary.target_account_id if salary else None
        if account_id is None:
            raise ValidationError(
                "Selecione uma conta bancária para efetivar o lançamento deste gasto."
            )
        self._validate_account(account_id)

        tx = Transaction(
            account_id=account_id,
            category_id=commitment_category_id,
            type="expense",
            direction="out",
            amount_cents=amount,
            occurred_on=occurred,
            description=row.description,
            notes=row.notes,
            status="settled",
            commitment_id=row.id,
            billing_month=month_str,
        )
        self.db.add(tx)
        self.db.commit()
        return self._hydrate_commitments([row], month_str)[0]

    def delete_commitment(self, commitment_id: int) -> None:
        """Exclui uma regra de gasto mensal preservando lançamentos históricos."""
        row = get_or_404(self.db, MonthlyCommitment, commitment_id, "Gasto mensal não encontrado.")
        self.db.delete(row)
        self.db.commit()

    def _compute_recommended_investment(
        self,
        salary: SalaryProfileRead | None,
        total_inflow_cents: int,
        total_commitments_cents: int,
        safety_buffer_cents: int,
    ) -> int:
        free_surplus = max(0, total_inflow_cents - total_commitments_cents - safety_buffer_cents)
        if salary is None:
            return free_surplus
        if salary.reserve_strategy == "fixed_amount":
            return min(salary.reserve_value, free_surplus)
        if salary.reserve_strategy == "percent":
            target = round(salary.amount_cents * salary.reserve_value / 10_000)
            return min(target, free_surplus)
        return free_surplus

    def get_overview(
        self,
        *,
        billing_month: str | None = None,
        forecast_months: int = 6,
    ) -> PlanningOverviewRead:
        """Calcula quanto guardar no próximo salário, alocação por cor e previsão de 6 meses."""
        year, month, month_str = _parse_billing_month(billing_month)
        salary = self.get_active_salary(year, month)

        accounts = AccountService(self.db).list_accounts(include_archived=False)
        current_balance_cents = sum(a.current_balance_cents for a in accounts)

        commitments = self.list_commitments(include_inactive=False, billing_month=month_str)
        revenues = list(self.db.scalars(select(ExternalRevenue)).all())
        active_cards = list(
            self.db.scalars(
                select(CreditCard)
                .where(CreditCard.is_archived.is_(False))
                .order_by(CreditCard.name.asc())
            ).all()
        )
        active_card_ids = {c.id for c in active_cards}
        card_entries = (
            list(
                self.db.scalars(
                    select(CardEntry).where(CardEntry.credit_card_id.in_(active_card_ids))
                ).all()
            )
            if active_card_ids
            else []
        )
        card_payments = (
            list(
                self.db.scalars(
                    select(CardStatementPayment).where(
                        CardStatementPayment.credit_card_id.in_(active_card_ids)
                    )
                ).all()
            )
            if active_card_ids
            else []
        )
        paid_map = {(p.credit_card_id, p.statement_month): p.amount_cents for p in card_payments}
        entries_sum_by_card_month: dict[tuple[int, str], int] = {}
        settled_commitments_by_month: dict[str, set[int]] = {}
        for entry in card_entries:
            key = (entry.credit_card_id, entry.statement_month)
            entries_sum_by_card_month[key] = (
                entries_sum_by_card_month.get(key, 0) + entry.installment_amount_cents
            )
            if entry.commitment_id is not None:
                settled_commitments_by_month.setdefault(entry.statement_month, set()).add(
                    entry.commitment_id
                )

        month_start = date(year, month, 1)
        month_end = date(year, month, calendar.monthrange(year, month)[1])
        expected_external_cents = sum(
            r.amount_cents for r in revenues if month_start <= r.expected_on <= month_end
        )

        expected_salary_cents = salary.amount_cents if salary else 0
        safety_buffer_cents = salary.safety_buffer_cents if salary else 0
        total_inflow_cents = expected_salary_cents + expected_external_cents

        boleto_fixed_total = 0
        boleto_fixed_remaining = 0
        credit_card_total = 0
        credit_card_remaining = 0
        variable_total = 0
        variable_remaining = 0
        slices: list[AllocationSlice] = []

        for item in commitments:
            # Compromissos efetivados diretamente na fatura já compõem a fatura real do cartão.
            if item.current_month_card_entry_id is not None:
                continue

            if item.payment_method == "credit_card":
                group = "credit_card"
                credit_card_total += item.amount_cents
                if not item.settled_current_month:
                    credit_card_remaining += item.amount_cents
            elif item.expense_nature == "variable":
                group = "variable"
                variable_total += item.amount_cents
                if not item.settled_current_month:
                    variable_remaining += item.amount_cents
            else:
                group = "boleto_fixed"
                boleto_fixed_total += item.amount_cents
                if not item.settled_current_month:
                    boleto_fixed_remaining += item.amount_cents

            slices.append(
                AllocationSlice(
                    label=item.description,
                    group=group,  # type: ignore[arg-type]
                    amount_cents=item.amount_cents,
                    color=item.color,
                    settled_in_month=item.settled_current_month,
                )
            )

        # Soma faturas reais dos cartões no ciclo atual sem duplicar compromissos efetivados.
        for card in active_cards:
            key = (card.id, month_str)
            paid_cents = paid_map.get(key, 0)
            entry_cents = entries_sum_by_card_month.get(key, 0)
            if paid_cents > 0:
                credit_card_total += paid_cents
                slices.append(
                    AllocationSlice(
                        label=f"Fatura {card.name} (Paga)",
                        group="credit_card",
                        amount_cents=paid_cents,
                        color=card.color,
                        settled_in_month=True,
                    )
                )
            elif entry_cents > 0:
                credit_card_total += entry_cents
                credit_card_remaining += entry_cents
                slices.append(
                    AllocationSlice(
                        label=f"Fatura {card.name}",
                        group="credit_card",
                        amount_cents=entry_cents,
                        color=card.color,
                        settled_in_month=False,
                    )
                )

        total_commitments = boleto_fixed_total + credit_card_total + variable_total
        total_remaining = boleto_fixed_remaining + credit_card_remaining + variable_remaining

        if safety_buffer_cents > 0:
            slices.append(
                AllocationSlice(
                    label="Margem de Segurança",
                    group="safety_buffer",
                    amount_cents=safety_buffer_cents,
                    color="#475569",
                )
            )

        recommended_investment = self._compute_recommended_investment(
            salary,
            total_inflow_cents,
            total_commitments,
            safety_buffer_cents,
        )
        if recommended_investment > 0:
            slices.append(
                AllocationSlice(
                    label="Disponível para Investir",
                    group="investment",
                    amount_cents=recommended_investment,
                    color="#157A4B",
                )
            )

        recommended_hold = total_remaining + safety_buffer_cents

        unlinked_card_commitments = [
            c for c in commitments if c.payment_method == "credit_card"
        ]
        forecast_points: list[MonthlyForecastPoint] = []
        cumulative_inv = 0
        for offset in range(max(1, min(forecast_months, 12))):
            fy, fm = _add_months(year, month, offset)
            fm_str = f"{fy:04d}-{fm:02d}"
            f_start = date(fy, fm, 1)
            f_end = date(fy, fm, calendar.monthrange(fy, fm)[1])
            f_ext = sum(
                r.amount_cents for r in revenues if f_start <= r.expected_on <= f_end
            )
            f_inflow = expected_salary_cents + f_ext

            if offset == 0:
                f_card_cents = credit_card_total
            else:
                settled_in_fm = settled_commitments_by_month.get(fm_str, set())
                planned_card_cents = sum(
                    c.amount_cents for c in unlinked_card_commitments if c.id not in settled_in_fm
                )
                real_card_cents = sum(
                    paid_map.get((c.id, fm_str), entries_sum_by_card_month.get((c.id, fm_str), 0))
                    for c in active_cards
                )
                f_card_cents = planned_card_cents + real_card_cents

            f_total_expenses = boleto_fixed_total + f_card_cents + variable_total
            f_inv = self._compute_recommended_investment(
                salary,
                f_inflow,
                f_total_expenses,
                safety_buffer_cents,
            )
            cumulative_inv += f_inv
            forecast_points.append(
                MonthlyForecastPoint(
                    month=fm_str,
                    salary_cents=expected_salary_cents,
                    external_revenues_cents=f_ext,
                    boleto_fixed_cents=boleto_fixed_total,
                    credit_card_cents=f_card_cents,
                    variable_cents=variable_total,
                    total_expenses_cents=f_total_expenses,
                    recommended_investment_cents=f_inv,
                    cumulative_investment_cents=cumulative_inv,
                )
            )

        return PlanningOverviewRead(
            billing_month=month_str,
            salary=salary,
            current_balance_cents=current_balance_cents,
            expected_salary_cents=expected_salary_cents,
            expected_external_revenues_cents=expected_external_cents,
            total_projected_inflow_cents=total_inflow_cents,
            boleto_fixed_total_cents=boleto_fixed_total,
            boleto_fixed_remaining_cents=boleto_fixed_remaining,
            credit_card_total_cents=credit_card_total,
            credit_card_remaining_cents=credit_card_remaining,
            variable_total_cents=variable_total,
            variable_remaining_cents=variable_remaining,
            total_commitments_cents=total_commitments,
            total_remaining_commitments_cents=total_remaining,
            safety_buffer_cents=safety_buffer_cents,
            recommended_reserve_to_hold_cents=recommended_hold,
            recommended_investment_cents=recommended_investment,
            allocation_slices=slices,
            forecast_months=forecast_points,
        )
