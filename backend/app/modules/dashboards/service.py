"""Serviço de gestão de dashboards, layouts GridStack e execução de widgets."""

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, ValidationError
from app.modules.analytics.date_presets import compose_effective_filters
from app.modules.analytics.registry import MetricRegistry, default_metric_registry
from app.modules.analytics.schemas import AnalyticsFilter, MetricResult, WidgetDataConfig
from app.modules.dashboards.models import Dashboard, DashboardWidget
from app.modules.dashboards.schemas import (
    DashboardCreate,
    DashboardLayoutUpdate,
    DashboardRead,
    DashboardUpdate,
    DashboardWidgetCreate,
    DashboardWidgetRead,
    DashboardWidgetUpdate,
    GridConfig,
    VisualConfig,
    WidgetLayout,
)
from app.shared.db_helpers import get_or_404


class DashboardService:
    """Coordena persistência visual e execução desacoplada das métricas de cada widget."""

    def __init__(self, db: Session, registry: MetricRegistry | None = None) -> None:
        self.db = db
        self.registry = registry or default_metric_registry

    def _validate_widget_config(
        self,
        data_config: WidgetDataConfig,
        visual_config: VisualConfig,
    ) -> None:
        """Garante que a métrica existe e é compatível com o tipo visual escolhido."""
        meta_map = {meta.id: meta for meta in self.registry.list_metadata()}
        meta = meta_map.get(data_config.metric)
        if meta is None:
            raise ValidationError(
                f"Métrica '{data_config.metric}' não suportada.",
                code="unknown_metric",
            )
        if visual_config.chart_type not in meta.supported_chart_types:
            raise ValidationError(
                f"O gráfico '{visual_config.chart_type}' não é compatível com '{meta.label}'.",
                code="incompatible_chart_type",
            )

    @staticmethod
    def _widget_to_read(widget: DashboardWidget) -> DashboardWidgetRead:
        return DashboardWidgetRead(
            id=widget.id,
            dashboard_id=widget.dashboard_id,
            title=widget.title,
            widget_type=widget.widget_type,  # type: ignore[arg-type]
            layout=WidgetLayout.model_validate(widget.layout_json or {}),
            data_config=WidgetDataConfig.model_validate(widget.data_config_json),
            visual_config=VisualConfig.model_validate(widget.visual_config_json or {}),
            sort_order=widget.sort_order,
            created_at=widget.created_at,
            updated_at=widget.updated_at,
        )

    def _dashboard_to_read(self, dashboard: Dashboard) -> DashboardRead:
        widgets = sorted(dashboard.widgets, key=lambda w: (w.sort_order, w.id))
        return DashboardRead(
            id=dashboard.id,
            name=dashboard.name,
            description=dashboard.description,
            is_default=dashboard.is_default,
            global_filters=AnalyticsFilter.model_validate(dashboard.global_filters_json or {}),
            grid_config=GridConfig.model_validate(dashboard.grid_config_json or {}),
            widgets=[self._widget_to_read(w) for w in widgets],
            created_at=dashboard.created_at,
            updated_at=dashboard.updated_at,
        )

    def _clear_default_flag(self, *, exclude_id: int | None = None) -> None:
        stmt = update(Dashboard).values(is_default=False)
        if exclude_id is not None:
            stmt = stmt.where(Dashboard.id != exclude_id)
        self.db.execute(stmt)

    def ensure_default_dashboard(self) -> None:
        """Cria um painel inicial equilibrado quando ainda não existe nenhum dashboard."""
        count = int(self.db.scalar(select(func.count(Dashboard.id))) or 0)
        if count > 0:
            return

        starter = Dashboard(
            name="Visão Geral",
            description="Painel inicial personalizável — ative Editar Layout para reorganizar.",
            is_default=True,
            global_filters_json=AnalyticsFilter(date_preset="current_month").model_dump(
                mode="json"
            ),
            grid_config_json=GridConfig().model_dump(mode="json"),
        )
        self.db.add(starter)
        self.db.flush()

        starter_widgets = [
            DashboardWidget(
                dashboard_id=starter.id,
                title="Saldo Consolidado",
                widget_type="kpi_card",
                layout_json=WidgetLayout(x=0, y=0, w=6, h=2, minW=3, minH=2).model_dump(),
                data_config_json=WidgetDataConfig(
                    metric="balance_total",
                    use_global_filters=True,
                ).model_dump(mode="json"),
                visual_config_json=VisualConfig(chart_type="kpi").model_dump(),
                sort_order=0,
            ),
            DashboardWidget(
                dashboard_id=starter.id,
                title="Resumo do Período",
                widget_type="kpi_card",
                layout_json=WidgetLayout(x=6, y=0, w=6, h=2, minW=3, minH=2).model_dump(),
                data_config_json=WidgetDataConfig(
                    metric="cashflow_summary",
                    use_global_filters=True,
                ).model_dump(mode="json"),
                visual_config_json=VisualConfig(chart_type="kpi").model_dump(),
                sort_order=1,
            ),
            DashboardWidget(
                dashboard_id=starter.id,
                title="Despesas por Categoria",
                widget_type="echarts_chart",
                layout_json=WidgetLayout(x=0, y=2, w=5, h=4, minW=3, minH=3).model_dump(),
                data_config_json=WidgetDataConfig(
                    metric="expense_by_category",
                    use_global_filters=True,
                ).model_dump(mode="json"),
                visual_config_json=VisualConfig(chart_type="donut", show_legend=True).model_dump(),
                sort_order=2,
            ),
            DashboardWidget(
                dashboard_id=starter.id,
                title="Receitas vs Despesas",
                widget_type="echarts_chart",
                layout_json=WidgetLayout(x=5, y=2, w=7, h=4, minW=4, minH=3).model_dump(),
                data_config_json=WidgetDataConfig(
                    metric="cashflow_series",
                    use_global_filters=False,
                    filters=AnalyticsFilter(date_preset="current_year", group_by="month"),
                ).model_dump(mode="json"),
                visual_config_json=VisualConfig(chart_type="bar", show_legend=True).model_dump(),
                sort_order=3,
            ),
            DashboardWidget(
                dashboard_id=starter.id,
                title="Lançamentos Recentes",
                widget_type="recent_transactions",
                layout_json=WidgetLayout(x=0, y=6, w=12, h=4, minW=4, minH=3).model_dump(),
                data_config_json=WidgetDataConfig(
                    metric="recent_transactions",
                    use_global_filters=True,
                    filters=AnalyticsFilter(limit=8),
                ).model_dump(mode="json"),
                visual_config_json=VisualConfig(chart_type="table").model_dump(),
                sort_order=4,
            ),
        ]
        self.db.add_all(starter_widgets)
        self.db.commit()

    def list_dashboards(self) -> list[DashboardRead]:
        """Lista todos os dashboards garantindo ao menos um painel inicial."""
        self.ensure_default_dashboard()
        dashboards = list(
            self.db.scalars(
                select(Dashboard).order_by(Dashboard.is_default.desc(), Dashboard.id.asc())
            ).all()
        )
        return [self._dashboard_to_read(dash) for dash in dashboards]

    def get_dashboard(self, dashboard_id: int) -> DashboardRead:
        """Obtém um dashboard específico com todos os widgets."""
        dashboard = get_or_404(self.db, Dashboard, dashboard_id, "Dashboard não encontrado.")
        return self._dashboard_to_read(dashboard)

    def create_dashboard(self, payload: DashboardCreate) -> DashboardRead:
        """Cria um novo dashboard vazio pronto para receber widgets."""
        if payload.is_default:
            self._clear_default_flag()

        dashboard = Dashboard(
            name=payload.name,
            description=payload.description.strip() if payload.description else None,
            is_default=payload.is_default,
            global_filters_json=payload.global_filters.model_dump(mode="json"),
            grid_config_json=payload.grid_config.model_dump(mode="json"),
        )
        self.db.add(dashboard)
        self.db.commit()
        self.db.refresh(dashboard)
        return self._dashboard_to_read(dashboard)

    def update_dashboard(self, dashboard_id: int, payload: DashboardUpdate) -> DashboardRead:
        """Atualiza nome, padrão ou filtros globais de um dashboard."""
        dashboard = get_or_404(self.db, Dashboard, dashboard_id, "Dashboard não encontrado.")
        updates = payload.model_dump(exclude_unset=True)

        if updates.get("is_default") is True:
            self._clear_default_flag(exclude_id=dashboard_id)
        if "description" in updates and updates["description"] is not None:
            updates["description"] = updates["description"].strip() or None
        if "global_filters" in updates and payload.global_filters is not None:
            dashboard.global_filters_json = payload.global_filters.model_dump(mode="json")
            updates.pop("global_filters")
        if "grid_config" in updates and payload.grid_config is not None:
            dashboard.grid_config_json = payload.grid_config.model_dump(mode="json")
            updates.pop("grid_config")

        for field, value in updates.items():
            setattr(dashboard, field, value)

        self.db.commit()
        self.db.refresh(dashboard)
        return self._dashboard_to_read(dashboard)

    def delete_dashboard(self, dashboard_id: int) -> None:
        """Remove dashboard mantendo ao menos um ativo e promovendo novo padrão se preciso."""
        dashboard = get_or_404(self.db, Dashboard, dashboard_id, "Dashboard não encontrado.")
        total = int(self.db.scalar(select(func.count(Dashboard.id))) or 0)
        if total <= 1:
            raise ConflictError(
                "Mantenha pelo menos um dashboard configurado.",
                code="last_dashboard_protected",
            )

        was_default = dashboard.is_default
        self.db.delete(dashboard)
        self.db.flush()

        if was_default:
            next_dash = self.db.scalar(select(Dashboard).order_by(Dashboard.id.asc()).limit(1))
            if next_dash is not None:
                next_dash.is_default = True

        self.db.commit()

    def duplicate_dashboard(self, dashboard_id: int) -> DashboardRead:
        """Cria uma cópia independente de um dashboard existente com todos os widgets."""
        source = get_or_404(self.db, Dashboard, dashboard_id, "Dashboard não encontrado.")
        copy_dash = Dashboard(
            name=f"{source.name} (Cópia)"[:120],
            description=source.description,
            is_default=False,
            global_filters_json=dict(source.global_filters_json or {}),
            grid_config_json=dict(source.grid_config_json or {}),
        )
        self.db.add(copy_dash)
        self.db.flush()

        for widget in source.widgets:
            self.db.add(
                DashboardWidget(
                    dashboard_id=copy_dash.id,
                    title=widget.title,
                    widget_type=widget.widget_type,
                    layout_json=dict(widget.layout_json or {}),
                    data_config_json=dict(widget.data_config_json or {}),
                    visual_config_json=dict(widget.visual_config_json or {}),
                    sort_order=widget.sort_order,
                )
            )

        self.db.commit()
        self.db.refresh(copy_dash)
        return self._dashboard_to_read(copy_dash)

    def add_widget(self, dashboard_id: int, payload: DashboardWidgetCreate) -> DashboardWidgetRead:
        """Adiciona um novo widget configurado ao dashboard."""
        dashboard = get_or_404(self.db, Dashboard, dashboard_id, "Dashboard não encontrado.")
        self._validate_widget_config(payload.data_config, payload.visual_config)

        widget = DashboardWidget(
            dashboard_id=dashboard.id,
            title=payload.title,
            widget_type=payload.widget_type,
            layout_json=payload.layout.model_dump(),
            data_config_json=payload.data_config.model_dump(mode="json"),
            visual_config_json=payload.visual_config.model_dump(),
            sort_order=payload.sort_order,
        )
        self.db.add(widget)
        self.db.commit()
        self.db.refresh(widget)
        return self._widget_to_read(widget)

    def update_widget(
        self,
        widget_id: int,
        payload: DashboardWidgetUpdate,
    ) -> DashboardWidgetRead:
        """Atualiza título, métrica, filtros ou estilo visual de um widget."""
        widget = get_or_404(self.db, DashboardWidget, widget_id, "Widget não encontrado.")

        next_data_config = (
            payload.data_config
            if payload.data_config is not None
            else WidgetDataConfig.model_validate(widget.data_config_json)
        )
        next_visual_config = (
            payload.visual_config
            if payload.visual_config is not None
            else VisualConfig.model_validate(widget.visual_config_json)
        )
        self._validate_widget_config(next_data_config, next_visual_config)

        if payload.title is not None:
            widget.title = payload.title
        if payload.widget_type is not None:
            widget.widget_type = payload.widget_type
        if payload.layout is not None:
            widget.layout_json = payload.layout.model_dump()
        if payload.data_config is not None:
            widget.data_config_json = payload.data_config.model_dump(mode="json")
        if payload.visual_config is not None:
            widget.visual_config_json = payload.visual_config.model_dump()
        if payload.sort_order is not None:
            widget.sort_order = payload.sort_order

        self.db.commit()
        self.db.refresh(widget)
        return self._widget_to_read(widget)

    def delete_widget(self, widget_id: int) -> None:
        """Remove um widget específico do dashboard."""
        widget = get_or_404(self.db, DashboardWidget, widget_id, "Widget não encontrado.")
        self.db.delete(widget)
        self.db.commit()

    def save_layout(self, dashboard_id: int, payload: DashboardLayoutUpdate) -> DashboardRead:
        """Persiste coordenadas e tamanhos do GridStack em lote para o dashboard."""
        dashboard = get_or_404(self.db, Dashboard, dashboard_id, "Dashboard não encontrado.")
        widgets_by_id = {w.id: w for w in dashboard.widgets}

        for item in payload.items:
            widget = widgets_by_id.get(item.widget_id)
            if widget is None:
                raise ValidationError(
                    f"Widget {item.widget_id} não pertence a este dashboard.",
                    code="widget_dashboard_mismatch",
                )
            widget.layout_json = item.layout.model_dump()
            if item.sort_order is not None:
                widget.sort_order = item.sort_order

        self.db.commit()
        self.db.refresh(dashboard)
        return self._dashboard_to_read(dashboard)

    def execute_widget_data(
        self,
        widget_id: int,
        *,
        override_filters: AnalyticsFilter | None = None,
    ) -> MetricResult:
        """Executa a métrica salva do widget combinando filtros globais/individuais/override."""
        widget = get_or_404(self.db, DashboardWidget, widget_id, "Widget não encontrado.")
        data_config = WidgetDataConfig.model_validate(widget.data_config_json)
        global_filters = AnalyticsFilter.model_validate(widget.dashboard.global_filters_json or {})

        effective_filters = compose_effective_filters(
            data_config.filters,
            use_global_filters=data_config.use_global_filters,
            global_filters=global_filters,
            override_filters=override_filters,
        )
        return self.registry.execute(data_config.metric, self.db, effective_filters)
