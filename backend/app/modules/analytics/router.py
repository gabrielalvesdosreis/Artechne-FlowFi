"""Rotas HTTP para descoberta de métricas e pré-visualização analítica."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.modules.analytics.registry import default_metric_registry
from app.modules.analytics.schemas import MetricMetadata, MetricResult, WidgetDataConfig

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/metrics", response_model=list[MetricMetadata])
def list_available_metrics() -> list[MetricMetadata]:
    """Lista todas as métricas registradas no MetricRegistry para o editor visual."""
    return default_metric_registry.list_metadata()


@router.post("/preview", response_model=MetricResult)
def preview_metric(
    payload: WidgetDataConfig,
    db: Annotated[Session, Depends(get_db)],
) -> MetricResult:
    """Executa uma métrica tipada antes de salvar o widget no dashboard."""
    return default_metric_registry.execute(payload.metric, db, payload.filters)
