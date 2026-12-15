"""Testes do MetricRegistry, pré-visualizações analíticas e CRUD de dashboards/widgets."""

from datetime import date

from fastapi.testclient import TestClient

from app.modules.analytics.date_presets import resolve_date_range
from app.modules.analytics.schemas import AnalyticsFilter


def _seed_analytics_dataset(client: TestClient) -> dict[str, int]:
    acc_checking = client.post(
        "/api/accounts",
        json={"name": "Conta Corrente", "type": "checking", "initial_balance_cents": 100_000},
    ).json()
    acc_savings = client.post(
        "/api/accounts",
        json={"name": "Reserva", "type": "savings", "initial_balance_cents": 50_000},
    ).json()

    cat_food = client.post(
        "/api/categories",
        json={"name": "Alimentação", "kind": "expense", "color": "#EF4444"},
    ).json()
    cat_market = client.post(
        "/api/categories",
        json={"name": "Mercado", "kind": "expense", "parent_id": cat_food["id"]},
    ).json()
    cat_salary = client.post(
        "/api/categories",
        json={"name": "Salário", "kind": "income", "color": "#10B981"},
    ).json()

    # Mês anterior (Novembro 2026): +3000,00 salário
    client.post(
        "/api/transactions",
        json={
            "account_id": acc_checking["id"],
            "category_id": cat_salary["id"],
            "type": "income",
            "amount_cents": 300_000,
            "occurred_on": "2026-11-10",
            "description": "Salário Nov",
        },
    )
    # Dezembro 2026: +2000,00 salário, -450,00 mercado, -150,00 pendente, 500,00 transferência
    client.post(
        "/api/transactions",
        json={
            "account_id": acc_checking["id"],
            "category_id": cat_salary["id"],
            "type": "income",
            "amount_cents": 200_000,
            "occurred_on": "2026-12-02",
            "description": "Salário Dez",
        },
    )
    client.post(
        "/api/transactions",
        json={
            "account_id": acc_checking["id"],
            "category_id": cat_market["id"],
            "type": "expense",
            "amount_cents": 45_000,
            "occurred_on": "2026-12-03",
            "description": "Compras mês",
        },
    )
    client.post(
        "/api/transactions",
        json={
            "account_id": acc_checking["id"],
            "category_id": cat_food["id"],
            "type": "expense",
            "amount_cents": 15_000,
            "occurred_on": "2026-12-05",
            "description": "Restaurante pendente",
            "status": "pending",
        },
    )
    client.post(
        "/api/transactions/transfers",
        json={
            "source_account_id": acc_checking["id"],
            "destination_account_id": acc_savings["id"],
            "amount_cents": 50_000,
            "occurred_on": "2026-12-04",
            "description": "Aporte reserva",
        },
    )
    return {
        "checking": acc_checking["id"],
        "savings": acc_savings["id"],
        "food": cat_food["id"],
        "market": cat_market["id"],
    }


def test_date_preset_resolution() -> None:
    """Confirma intervalos exatos dos presets de período."""
    ref = date(2026, 2, 15)
    start, end = resolve_date_range(AnalyticsFilter(date_preset="current_month"), today=ref)
    assert start == date(2026, 2, 1)
    assert end == date(2026, 2, 28)

    y_start, y_end = resolve_date_range(AnalyticsFilter(date_preset="current_year"), today=ref)
    assert y_start == date(2026, 1, 1)
    assert y_end == date(2026, 12, 31)


def test_analytics_metrics_exclude_transfers_from_cashflow_and_preserve_balances(
    client: TestClient,
) -> None:
    """Valida todas as métricas do MetricRegistry contra distorções por transferência."""
    ids = _seed_analytics_dataset(client)

    metrics = client.get("/api/analytics/metrics").json()
    assert len(metrics) == 10

    # Saldo total efetivado = 100k + 50k + 300k + 200k - 45k (transferência anula) = 605k
    bal_resp = client.post(
        "/api/analytics/preview",
        json={"metric": "balance_total", "filters": {"date_preset": "all_time"}},
    )
    assert bal_resp.status_code == 200
    assert bal_resp.json()["primary_cents"] == 605_000
    assert bal_resp.json()["items"][1]["value_cents"] == 590_000

    # Cashflow de Dezembro (somente settled): +200k receita, -45k despesa, transferência ignorada
    cf_resp = client.post(
        "/api/analytics/preview",
        json={
            "metric": "cashflow_summary",
            "filters": {
                "date_preset": "custom",
                "date_from": "2026-12-01",
                "date_to": "2026-12-31",
            },
        },
    ).json()
    assert cf_resp["primary_cents"] == 155_000
    assert cf_resp["items"][0]["value_cents"] == 200_000
    assert cf_resp["items"][1]["value_cents"] == 45_000

    # Breakdown por categoria filtrando categoria pai expande subcategoria Mercado
    cat_resp = client.post(
        "/api/analytics/preview",
        json={
            "metric": "expense_by_category",
            "filters": {
                "date_preset": "custom",
                "date_from": "2026-12-01",
                "date_to": "2026-12-31",
                "category_ids": [ids["food"]],
                "include_pending": True,
            },
        },
    ).json()
    assert cat_resp["total_cents"] == 60_000
    assert {item["label"] for item in cat_resp["items"]} == {"Mercado", "Alimentação"}

    # Evolução do saldo começando em 2026-12 deve carregar saldo prévio de Nov (150k + 300k = 450k)
    evo_resp = client.post(
        "/api/analytics/preview",
        json={
            "metric": "balance_evolution",
            "filters": {
                "date_preset": "custom",
                "date_from": "2026-12-01",
                "date_to": "2026-12-31",
                "group_by": "month",
            },
        },
    ).json()
    assert evo_resp["labels"] == ["2026-12"]
    assert evo_resp["series"][0]["values_cents"] == [605_000]

    # Saldo por conta reflete saída (-50k) na corrente e entrada (+50k) na reserva
    by_acc = client.post(
        "/api/analytics/preview",
        json={"metric": "balance_by_account", "filters": {"date_preset": "all_time"}},
    ).json()
    by_label = {item["label"]: item["value_cents"] for item in by_acc["items"]}
    assert by_label["Conta Corrente"] == 505_000
    assert by_label["Reserva"] == 100_000

    # Taxa de poupança em Dezembro: (200k - 45k) / 200k = 77.50% -> 7750 bps
    savings_rate = client.post(
        "/api/analytics/preview",
        json={
            "metric": "savings_rate",
            "filters": {
                "date_preset": "custom",
                "date_from": "2026-12-01",
                "date_to": "2026-12-31",
            },
        },
    ).json()
    assert savings_rate["primary_unit"] == "percent"
    assert savings_rate["primary_cents"] == 7750

    # Comparação Dez vs Nov (Nov tinha +300k, Dez tem +155k -> delta -145k)
    comparison = client.post(
        "/api/analytics/preview",
        json={
            "metric": "period_comparison",
            "filters": {
                "date_preset": "custom",
                "date_from": "2026-12-01",
                "date_to": "2026-12-31",
            },
        },
    ).json()
    assert comparison["primary_cents"] == -145_000
    assert comparison["items"][0]["value_cents"] == 300_000


def test_dashboards_seed_crud_layout_and_widget_execution(client: TestClient) -> None:
    """Valida seed automático, criação/duplicação, layout GridStack e override por widget."""
    _seed_analytics_dataset(client)

    # Primeiro GET cria exatamente 1 dashboard padrão com 5 widgets
    dashboards = client.get("/api/dashboards").json()
    assert len(dashboards) == 1
    default_dash = dashboards[0]
    assert default_dash["is_default"] is True
    assert len(default_dash["widgets"]) == 5

    # Segunda chamada não duplica o painel inicial
    assert len(client.get("/api/dashboards").json()) == 1

    # Protege exclusão do último dashboard
    last_del = client.delete(f"/api/dashboards/{default_dash['id']}")
    assert last_del.status_code == 409

    # Duplicar dashboard preserva widgets e cria segundo painel
    dup = client.post(f"/api/dashboards/{default_dash['id']}/duplicate")
    assert dup.status_code == 201
    dup_dash = dup.json()
    assert dup_dash["is_default"] is False
    assert len(dup_dash["widgets"]) == 5

    # Adicionar widget com chart_type incompatível deve falhar com 422
    bad_widget = client.post(
        f"/api/dashboards/{dup_dash['id']}/widgets",
        json={
            "title": "Inválido",
            "widget_type": "echarts_chart",
            "data_config": {"metric": "balance_total"},
            "visual_config": {"chart_type": "pie"},
        },
    )
    assert bad_widget.status_code == 422

    # Adicionar widget válido e persistir novo layout GridStack
    added = client.post(
        f"/api/dashboards/{dup_dash['id']}/widgets",
        json={
            "title": "Evolução Anual",
            "widget_type": "echarts_chart",
            "layout": {"x": 0, "y": 10, "w": 6, "h": 4},
            "data_config": {
                "metric": "balance_evolution",
                "use_global_filters": False,
                "filters": {"date_preset": "all_time", "group_by": "month"},
            },
            "visual_config": {"chart_type": "area", "show_legend": False},
        },
    )
    assert added.status_code == 201
    widget_id = added.json()["id"]

    layout_patch = client.patch(
        f"/api/dashboards/{dup_dash['id']}/layout",
        json={
            "items": [
                {
                    "widget_id": widget_id,
                    "layout": {"x": 2, "y": 12, "w": 8, "h": 5, "minW": 3, "minH": 3},
                }
            ]
        },
    )
    assert layout_patch.status_code == 200
    updated_widget = next(w for w in layout_patch.json()["widgets"] if w["id"] == widget_id)
    assert updated_widget["layout"]["x"] == 2
    assert updated_widget["layout"]["w"] == 8

    # Executa widget salvo sem override e depois com override temporário
    data_default = client.post(f"/api/dashboards/widgets/{widget_id}/data").json()
    assert data_default["labels"] == ["2026-11", "2026-12"]
    assert data_default["series"][0]["values_cents"] == [450_000, 605_000]

    data_override = client.post(
        f"/api/dashboards/widgets/{widget_id}/data",
        json={
            "override_filters": {
                "date_preset": "custom",
                "date_from": "2026-12-01",
                "date_to": "2026-12-31",
                "include_pending": True,
                "group_by": "month",
            }
        },
    ).json()
    assert data_override["series"][0]["values_cents"] == [590_000]

    # Remover widget e depois remover o dashboard duplicado
    assert client.delete(f"/api/dashboards/widgets/{widget_id}").status_code == 204
    assert client.delete(f"/api/dashboards/{dup_dash['id']}").status_code == 204
