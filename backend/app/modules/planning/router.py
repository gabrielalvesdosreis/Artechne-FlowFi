"""Rotas HTTP de planejamento: salário, faturamentos externos, gastos mensais e previsões."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.planning.schemas import (
    ExternalRevenueCreate,
    ExternalRevenueRead,
    ExternalRevenueUpdate,
    MonthlyCommitmentCreate,
    MonthlyCommitmentRead,
    MonthlyCommitmentUpdate,
    PlanningOverviewRead,
    ReceiveRevenueRequest,
    ReceiveSalaryRequest,
    SalaryProfileRead,
    SalaryProfileUpsert,
    SettleCommitmentRequest,
)
from app.modules.planning.service import PlanningService

router = APIRouter(prefix="/planning", tags=["planning"])


def get_planning_service(db: Annotated[Session, Depends(get_db)]) -> PlanningService:
    """Instancia PlanningService ligado à sessão da requisição."""
    return PlanningService(db)


PlanningServiceDep = Annotated[PlanningService, Depends(get_planning_service)]


@router.get("/overview", response_model=PlanningOverviewRead)
def get_planning_overview(
    service: PlanningServiceDep,
    billing_month: Annotated[str | None, Query(pattern=r"^\d{4}-\d{2}$")] = None,
    forecast_months: Annotated[int, Query(ge=1, le=12)] = 6,
) -> PlanningOverviewRead:
    """Retorna cálculo de reserva do salário, fatias por cor e projeção mensal."""
    return service.get_overview(billing_month=billing_month, forecast_months=forecast_months)


@router.get("/salary", response_model=SalaryProfileRead | None)
def get_salary(service: PlanningServiceDep) -> SalaryProfileRead | None:
    """Obtém a configuração ativa de salário."""
    return service.get_active_salary()


@router.put("/salary", response_model=SalaryProfileRead)
def upsert_salary(payload: SalaryProfileUpsert, service: PlanningServiceDep) -> SalaryProfileRead:
    """Cria ou atualiza salário, regra de recebimento e estratégia de reserva."""
    return service.upsert_salary(payload)


@router.post("/salary/receive", status_code=status.HTTP_201_CREATED)
def receive_salary(
    payload: ReceiveSalaryRequest, service: PlanningServiceDep
) -> dict[str, int | str]:
    """Lança o recebimento real do salário na conta destino."""
    return service.receive_salary(payload)


@router.get("/revenues", response_model=list[ExternalRevenueRead])
def list_revenues(service: PlanningServiceDep) -> list[ExternalRevenueRead]:
    """Lista faturamentos externos previstos e recebidos."""
    return service.list_revenues()


@router.post("/revenues", response_model=ExternalRevenueRead, status_code=status.HTTP_201_CREATED)
def create_revenue(
    payload: ExternalRevenueCreate, service: PlanningServiceDep
) -> ExternalRevenueRead:
    """Cadastra novo faturamento externo."""
    return service.create_revenue(payload)


@router.patch("/revenues/{revenue_id}", response_model=ExternalRevenueRead)
def update_revenue(
    revenue_id: int, payload: ExternalRevenueUpdate, service: PlanningServiceDep
) -> ExternalRevenueRead:
    """Atualiza um faturamento externo."""
    return service.update_revenue(revenue_id, payload)


@router.post("/revenues/{revenue_id}/receive", response_model=ExternalRevenueRead)
def receive_revenue(
    revenue_id: int, payload: ReceiveRevenueRequest, service: PlanningServiceDep
) -> ExternalRevenueRead:
    """Confirma o recebimento do faturamento externo lançando receita efetivada."""
    return service.receive_revenue(revenue_id, payload)


@router.delete("/revenues/{revenue_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_revenue(revenue_id: int, service: PlanningServiceDep) -> Response:
    """Exclui um faturamento externo."""
    service.delete_revenue(revenue_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/commitments", response_model=list[MonthlyCommitmentRead])
def list_commitments(
    service: PlanningServiceDep,
    include_inactive: Annotated[bool, Query()] = False,
    billing_month: Annotated[str | None, Query(pattern=r"^\d{4}-\d{2}$")] = None,
) -> list[MonthlyCommitmentRead]:
    """Lista gastos mensais recorrentes com status de pagamento no mês."""
    return service.list_commitments(include_inactive=include_inactive, billing_month=billing_month)


@router.post(
    "/commitments", response_model=MonthlyCommitmentRead, status_code=status.HTTP_201_CREATED
)
def create_commitment(
    payload: MonthlyCommitmentCreate, service: PlanningServiceDep
) -> MonthlyCommitmentRead:
    """Cadastra um gasto mensal recorrente com valor, dia, meio e cor."""
    return service.create_commitment(payload)


@router.patch("/commitments/{commitment_id}", response_model=MonthlyCommitmentRead)
def update_commitment(
    commitment_id: int, payload: MonthlyCommitmentUpdate, service: PlanningServiceDep
) -> MonthlyCommitmentRead:
    """Edita dados ou cor de um gasto mensal."""
    return service.update_commitment(commitment_id, payload)


@router.post("/commitments/{commitment_id}/settle", response_model=MonthlyCommitmentRead)
def settle_commitment(
    commitment_id: int, payload: SettleCommitmentRequest, service: PlanningServiceDep
) -> MonthlyCommitmentRead:
    """Efetiva o pagamento do gasto mensal na competência escolhida."""
    return service.settle_commitment(commitment_id, payload)


@router.delete("/commitments/{commitment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_commitment(commitment_id: int, service: PlanningServiceDep) -> Response:
    """Remove um gasto mensal recorrente."""
    service.delete_commitment(commitment_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
