"""Testes de planejamento: salário, faturamentos, gastos mensais com cores e projeção."""

from datetime import date

from fastapi.testclient import TestClient


def test_salary_commitments_colors_revenues_and_projection(client: TestClient) -> None:
    acc = client.post(
        "/api/accounts",
        json={"name": "Conta Principal", "type": "checking", "initial_balance_cents": 100_000},
    ).json()
    cat_inc = client.post(
        "/api/categories",
        json={"name": "Serviços", "kind": "income", "color": "#157A4B"},
    ).json()
    cat_exp = client.post(
        "/api/categories",
        json={"name": "Moradia", "kind": "expense", "color": "#0284C7"},
    ).json()

    # 1. Configura salário com dia em aberto (manual) e margem de segurança
    salary_res = client.put(
        "/api/planning/salary",
        json={
            "name": "Salário Mensal",
            "amount_cents": 800_000,
            "payday_rule": "manual",
            "next_payday_on": None,
            "target_account_id": acc["id"],
            "reserve_strategy": "surplus",
            "safety_buffer_cents": 50_000,
        },
    )
    assert salary_res.status_code == 200
    assert salary_res.json()["resolved_payday_on"] is None

    # Usuário decide preencher quando o salário cai e ajusta regra de dia útil
    salary_edit = client.put(
        "/api/planning/salary",
        json={
            "name": "Salário Mensal",
            "amount_cents": 800_000,
            "payday_rule": "business_day",
            "payday_value": 5,
            "target_account_id": acc["id"],
            "reserve_strategy": "surplus",
            "safety_buffer_cents": 50_000,
        },
    )
    assert salary_edit.status_code == 200
    assert salary_edit.json()["resolved_payday_on"] is not None

    # 2. Cadastra gastos mensais com cores distintas (boleto fixo, cartão, variável)
    c_agua = client.post(
        "/api/planning/commitments",
        json={
            "description": "Água",
            "category_id": cat_exp["id"],
            "amount_cents": 15_000,
            "due_day": 10,
            "payment_method": "boleto_debit",
            "expense_nature": "fixed",
            "account_id": acc["id"],
            "color": "#0284C7",
        },
    ).json()
    c_nubank = client.post(
        "/api/planning/commitments",
        json={
            "description": "Cartão Nubank",
            "category_id": cat_exp["id"],
            "amount_cents": 200_000,
            "due_day": 15,
            "payment_method": "credit_card",
            "expense_nature": "fixed",
            "card_label": "Nubank",
            "color": "#820AD1",
        },
    ).json()
    c_caixa = client.post(
        "/api/planning/commitments",
        json={
            "description": "Cartão Caixa",
            "category_id": cat_exp["id"],
            "amount_cents": 100_000,
            "due_day": 20,
            "payment_method": "credit_card",
            "expense_nature": "fixed",
            "card_label": "Caixa",
            "color": "#005CA9",
        },
    ).json()
    c_mercado = client.post(
        "/api/planning/commitments",
        json={
            "description": "Alimentação",
            "category_id": cat_exp["id"],
            "amount_cents": 120_000,
            "due_day": 1,
            "payment_method": "boleto_debit",
            "expense_nature": "variable",
            "account_id": acc["id"],
            "color": "#157A4B",
        },
    ).json()

    # Exige categoria em gastos mensais e faturamentos externos
    missing_comm_cat = client.post(
        "/api/planning/commitments",
        json={
            "description": "Sem categoria",
            "amount_cents": 5_000,
            "due_day": 5,
            "payment_method": "boleto_debit",
        },
    )
    assert missing_comm_cat.status_code == 422

    missing_rev_cat = client.post(
        "/api/planning/revenues",
        json={
            "description": "Sem categoria",
            "amount_cents": 25_000,
            "expected_on": date.today().isoformat(),
            "account_id": acc["id"],
        },
    )
    assert missing_rev_cat.status_code == 422
    assert c_nubank["color"] == "#820AD1"
    assert c_caixa["color"] == "#005CA9"
    assert c_mercado["expense_nature"] == "variable"

    # 3. Cadastra faturamento externo para o mês corrente
    today_iso = date.today().isoformat()
    rev = client.post(
        "/api/planning/revenues",
        json={
            "description": "Projeto API Cliente",
            "client_name": "Alfa",
            "amount_cents": 150_000,
            "expected_on": today_iso,
            "account_id": acc["id"],
            "category_id": cat_inc["id"],
        },
    ).json()

    # 4. Consulta visão consolidada antes de quitar Água
    billing_month = date.today().strftime("%Y-%m")
    ov1 = client.get(f"/api/planning/overview?billing_month={billing_month}").json()
    # Inflow: 8000 + 1500 = 9500 (950_000)
    # Commitments: 150 + 2000 + 1000 + 1200 = 4350 (435_000)
    # Safety buffer: 500 (50_000) -> Hold = 485_000, Invest = 950_000 - 485_000 = 465_000
    assert ov1["total_projected_inflow_cents"] == 950_000
    assert ov1["boleto_fixed_total_cents"] == 15_000
    assert ov1["credit_card_total_cents"] == 300_000
    assert ov1["variable_total_cents"] == 120_000
    assert ov1["recommended_reserve_to_hold_cents"] == 485_000
    assert ov1["recommended_investment_cents"] == 465_000
    colors_by_label = {s["label"]: s["color"] for s in ov1["allocation_slices"]}
    assert colors_by_label["Cartão Nubank"] == "#820AD1"
    assert colors_by_label["Cartão Caixa"] == "#005CA9"
    assert colors_by_label["Água"] == "#0284C7"

    # 5. Efetiva pagamento da Água no mês -> reduz o valor restante a guardar, sem duplicar
    settled = client.post(
        f"/api/planning/commitments/{c_agua['id']}/settle",
        json={"billing_month": billing_month},
    )
    assert settled.status_code == 200
    assert settled.json()["settled_current_month"] is True

    # Repetir na mesma competência retorna conflito 409
    dup = client.post(
        f"/api/planning/commitments/{c_agua['id']}/settle",
        json={"billing_month": billing_month},
    )
    assert dup.status_code == 409

    ov2 = client.get(f"/api/planning/overview?billing_month={billing_month}").json()
    assert ov2["boleto_fixed_remaining_cents"] == 0
    assert ov2["recommended_reserve_to_hold_cents"] == 470_000

    # 6. Recebe faturamento externo e salário -> gera lançamentos reais em conta
    recv_rev = client.post(f"/api/planning/revenues/{rev['id']}/receive", json={})
    assert recv_rev.status_code == 200
    assert recv_rev.json()["status"] == "received"
    assert recv_rev.json()["transaction_id"] is not None

    recv_sal = client.post("/api/planning/salary/receive", json={})
    assert recv_sal.status_code == 201

    acc_after = client.get(f"/api/accounts/{acc['id']}").json()
    # 1000 - 150 (Agua) + 1500 (Projeto) + 8000 (Salario) = 10350 -> 1_035_000
    assert acc_after["current_balance_cents"] == 1_035_000

    # 7. Valida novas métricas no MetricRegistry via /api/analytics/preview
    for metric_id in (
        "salary_allocation_kpi",
        "salary_allocation_breakdown",
        "commitments_by_group",
        "investment_forecast_series",
    ):
        res = client.post(
            "/api/analytics/preview",
            json={"metric": metric_id, "use_global_filters": True},
        )
        assert res.status_code == 200, f"Falha métrica {metric_id}: {res.text}"
