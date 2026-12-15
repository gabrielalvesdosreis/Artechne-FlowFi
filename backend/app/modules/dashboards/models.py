"""Modelos ORM da camada visual (dashboards e widgets), isolados dos dados financeiros."""

from typing import Any

from sqlalchemy import JSON, Boolean, CheckConstraint, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base, TimestampMixin


def _default_grid_config() -> dict[str, Any]:
    """Configuração padrão do GridStack para novos dashboards."""
    return {"columns": 12, "cellHeight": 80, "margin": 12}


class Dashboard(TimestampMixin, Base):
    """Painel personalizável contendo filtros globais e configuração do GridStack."""

    __tablename__ = "dashboards"
    __table_args__ = (CheckConstraint("length(trim(name)) > 0", name="non_empty_name"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_default: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    global_filters_json: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        nullable=False,
        default=dict,
    )
    grid_config_json: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        nullable=False,
        default=_default_grid_config,
    )

    widgets: Mapped[list["DashboardWidget"]] = relationship(
        back_populates="dashboard",
        cascade="all, delete-orphan",
        order_by="DashboardWidget.sort_order",
    )


class DashboardWidget(TimestampMixin, Base):
    """Configuração isolada de posição, fonte métrica e estilo visual de um widget."""

    __tablename__ = "dashboard_widgets"
    __table_args__ = (
        CheckConstraint("length(trim(title)) > 0", name="non_empty_title"),
        CheckConstraint("length(trim(widget_type)) > 0", name="non_empty_widget_type"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    dashboard_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("dashboards.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    widget_type: Mapped[str] = mapped_column(String(50), nullable=False)
    layout_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    data_config_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    visual_config_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    dashboard: Mapped[Dashboard] = relationship(back_populates="widgets")
