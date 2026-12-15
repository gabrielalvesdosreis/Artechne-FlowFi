"""Esquemas Pydantic do módulo de dashboards e widgets."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.modules.analytics.schemas import AnalyticsFilter, WidgetDataConfig
from app.shared.schemas import NonEmptyStr

WidgetType = Literal["kpi_card", "echarts_chart", "recent_transactions"]
ChartType = Literal["kpi", "bar", "line", "area", "pie", "donut", "table"]


class WidgetLayout(BaseModel):
    """Coordenadas de grade do widget no GridStack.js."""

    x: int = Field(default=0, ge=0)
    y: int = Field(default=0, ge=0)
    w: int = Field(default=4, ge=2, le=12)
    h: int = Field(default=3, ge=2, le=24)
    minW: int = Field(default=2, ge=1, le=12)
    minH: int = Field(default=2, ge=1, le=12)


class VisualConfig(BaseModel):
    """Preferências visuais do widget desacopladas da fonte métrica."""

    chart_type: ChartType = "bar"
    show_legend: bool = True
    palette: str = "default"


class GridConfig(BaseModel):
    """Configurações globais de grade do GridStack para o dashboard."""

    columns: int = Field(default=12, ge=4, le=24)
    cellHeight: int = Field(default=84, ge=40, le=200)
    margin: int = Field(default=12, ge=0, le=40)


class DashboardWidgetCreate(BaseModel):
    """Payload para criação de widget em um dashboard."""

    title: NonEmptyStr = Field(max_length=120)
    widget_type: WidgetType
    layout: WidgetLayout = Field(default_factory=WidgetLayout)
    data_config: WidgetDataConfig
    visual_config: VisualConfig = Field(default_factory=VisualConfig)
    sort_order: int = 0


class DashboardWidgetUpdate(BaseModel):
    """Payload parcial para edição de configuração ou layout de um widget."""

    title: NonEmptyStr | None = Field(default=None, max_length=120)
    widget_type: WidgetType | None = None
    layout: WidgetLayout | None = None
    data_config: WidgetDataConfig | None = None
    visual_config: VisualConfig | None = None
    sort_order: int | None = None


class DashboardWidgetRead(BaseModel):
    """Representação completa de widget retornado pela API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    dashboard_id: int
    title: str
    widget_type: WidgetType
    layout: WidgetLayout
    data_config: WidgetDataConfig
    visual_config: VisualConfig
    sort_order: int
    created_at: datetime
    updated_at: datetime


class WidgetLayoutPatchItem(BaseModel):
    """Item individual enviado ao salvar posições após arrastar/redimensionar no GridStack."""

    widget_id: int
    layout: WidgetLayout
    sort_order: int | None = None


class DashboardLayoutUpdate(BaseModel):
    """Lote de posições do GridStack para persistência atômica."""

    items: list[WidgetLayoutPatchItem]


class WidgetDataOverrideRequest(BaseModel):
    """Filtros temporários opcionais aplicados na execução de um widget salvo."""

    override_filters: AnalyticsFilter | None = None


class DashboardCreate(BaseModel):
    """Payload de criação de um novo dashboard."""

    name: NonEmptyStr = Field(max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    is_default: bool = False
    global_filters: AnalyticsFilter = Field(default_factory=AnalyticsFilter)
    grid_config: GridConfig = Field(default_factory=GridConfig)


class DashboardUpdate(BaseModel):
    """Payload parcial de atualização de metadados ou filtros globais do dashboard."""

    name: NonEmptyStr | None = Field(default=None, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    is_default: bool | None = None
    global_filters: AnalyticsFilter | None = None
    grid_config: GridConfig | None = None


class DashboardRead(BaseModel):
    """Representação completa de dashboard com seus widgets ordenados."""

    id: int
    name: str
    description: str | None
    is_default: bool
    global_filters: AnalyticsFilter
    grid_config: GridConfig | dict[str, Any]
    widgets: list[DashboardWidgetRead]
    created_at: datetime
    updated_at: datetime
