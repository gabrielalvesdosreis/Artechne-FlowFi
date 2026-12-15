"""Rotas HTTP para CRUD de dashboards, layouts GridStack e dados por widget."""

from typing import Annotated

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.analytics.schemas import MetricResult
from app.modules.dashboards.schemas import (
    DashboardCreate,
    DashboardLayoutUpdate,
    DashboardRead,
    DashboardUpdate,
    DashboardWidgetCreate,
    DashboardWidgetRead,
    DashboardWidgetUpdate,
    WidgetDataOverrideRequest,
)
from app.modules.dashboards.service import DashboardService

router = APIRouter(prefix="/dashboards", tags=["dashboards"])


def get_dashboard_service(db: Annotated[Session, Depends(get_db)]) -> DashboardService:
    """Instancia DashboardService com sessão da requisição."""
    return DashboardService(db)


DashboardServiceDep = Annotated[DashboardService, Depends(get_dashboard_service)]


@router.get("", response_model=list[DashboardRead])
def list_dashboards(service: DashboardServiceDep) -> list[DashboardRead]:
    """Lista todos os dashboards (criando o painel inicial se ainda não houver nenhum)."""
    return service.list_dashboards()


@router.post("", response_model=DashboardRead, status_code=status.HTTP_201_CREATED)
def create_dashboard(payload: DashboardCreate, service: DashboardServiceDep) -> DashboardRead:
    """Cria um novo dashboard personalizável."""
    return service.create_dashboard(payload)


@router.patch("/widgets/{widget_id}", response_model=DashboardWidgetRead)
def update_widget(
    widget_id: int,
    payload: DashboardWidgetUpdate,
    service: DashboardServiceDep,
) -> DashboardWidgetRead:
    """Atualiza configurações visuais, filtros ou métrica de um widget."""
    return service.update_widget(widget_id, payload)


@router.delete("/widgets/{widget_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_widget(widget_id: int, service: DashboardServiceDep) -> Response:
    """Remove um widget do dashboard."""
    service.delete_widget(widget_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/widgets/{widget_id}/data", response_model=MetricResult)
def execute_widget_data(
    widget_id: int,
    service: DashboardServiceDep,
    payload: WidgetDataOverrideRequest | None = None,
) -> MetricResult:
    """Carrega dados de um widget individual sob demanda (aceitando override de filtro)."""
    override = payload.override_filters if payload else None
    return service.execute_widget_data(widget_id, override_filters=override)


@router.get("/{dashboard_id}", response_model=DashboardRead)
def get_dashboard(dashboard_id: int, service: DashboardServiceDep) -> DashboardRead:
    """Retorna um dashboard completo pelo ID."""
    return service.get_dashboard(dashboard_id)


@router.patch("/{dashboard_id}", response_model=DashboardRead)
def update_dashboard(
    dashboard_id: int,
    payload: DashboardUpdate,
    service: DashboardServiceDep,
) -> DashboardRead:
    """Atualiza metadados ou filtros globais do dashboard."""
    return service.update_dashboard(dashboard_id, payload)


@router.delete("/{dashboard_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_dashboard(dashboard_id: int, service: DashboardServiceDep) -> Response:
    """Exclui um dashboard (protegendo o último restante)."""
    service.delete_dashboard(dashboard_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/{dashboard_id}/duplicate", response_model=DashboardRead, status_code=status.HTTP_201_CREATED
)
def duplicate_dashboard(dashboard_id: int, service: DashboardServiceDep) -> DashboardRead:
    """Duplica um dashboard existente com todos os seus widgets."""
    return service.duplicate_dashboard(dashboard_id)


@router.patch("/{dashboard_id}/layout", response_model=DashboardRead)
def save_dashboard_layout(
    dashboard_id: int,
    payload: DashboardLayoutUpdate,
    service: DashboardServiceDep,
) -> DashboardRead:
    """Salva o layout atualizado do GridStack para os widgets do dashboard."""
    return service.save_layout(dashboard_id, payload)


@router.post(
    "/{dashboard_id}/widgets",
    response_model=DashboardWidgetRead,
    status_code=status.HTTP_201_CREATED,
)
def add_widget(
    dashboard_id: int,
    payload: DashboardWidgetCreate,
    service: DashboardServiceDep,
) -> DashboardWidgetRead:
    """Adiciona um novo widget a um dashboard existente."""
    return service.add_widget(dashboard_id, payload)
