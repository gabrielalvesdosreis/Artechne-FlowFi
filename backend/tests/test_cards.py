"""Testes de cartões de crédito, fechamento, parcelamento em Nx, quitação e métricas Nubank."""

from datetime import date

from fastapi.testclient import TestClient

from app.modules.cards.service import resolve_statement_month, split_installment_cents


def test_cycle_resolution_and_exact_cent_splitting() -> None:
    """Valida regra de fechamento (Nubank e Caixa) e divisão exata sem perder centavos."""
    # Cartão estilo Nubank: fecha dia 28, vence dia 05 do mês seguinte.
    assert resolve_statement_month(date(2026, 12, 18), closing_day=28, due_day=5) == "2027-01"
    assert resolve_statement_month(date(2026, 12, 28), closing_day=28, due_day=5) == "2027-02"

    # Cartão estilo Caixa: fecha dia 05, vence dia 12 do mesmo mês.
    assert resolve_statement_month(date(2026, 12, 4), closing_day=5, due_day=12) == "2026-12"
    assert resolve_statement_month(date(2026, 12, 5), closing_day=5, due_day=12) == "2027-01"

    total_3x, parcels_3x = split_installment_cents(
        amount_mode="total", amount_cents=10_000, installment_total=3
    )
    assert total_3x == 10_000
    assert parcels_3x == [3_334, 3_333, 3_333]
    assert sum(parcels_3x) == 10_000

    total_by_parcel, parcels_4x = split_installment_cents(
        amount_mode="installment", amount_cents=15_000, installment_total=4
    )
    assert total_by_parcel == 60_000
    assert parcels_4x == [15_000, 15_000, 15_000, 15_000]


def test_cards_installments_statement_payment_and_planning_integration(client: TestClient) -> None:
    """Valida CRUD de cartões, total/parcela, quitação e planejamento sem dupla contagem."""
    acc = client.post(
        "/api/accounts",
        json={"name": "Conta Corrente", "type": "checking", "initial_balance_cents": 500_000},
    ).json()
    cat = client.post(
        "/api/categories",
        json={"name": "Eletrônicos", "kind": "expense", "color": "#820AD1"},
    ).json()

    # 1. Cadastra Nubank e Caixa com cores distintas
    nubank = client.post(
        "/api/cards",
        json={
            "name": "Nubank",
            "color": "#820AD1",
            "limit_cents": 500_000,
            "closing_day": 25,
            "due_day": 5,
            "default_account_id": acc["id"],
        },
    )
    assert nubank.status_code == 201
    nb = nubank.json()

    caixa = client.post(
        "/api/cards",
        json={
            "name": "Caixa",
            "ownership_type": "pj",
            "color": "#005CA9",
            "limit_cents": 300_000,
            "closing_day": 10,
            "due_day": 18,
            "default_account_id": acc["id"],
        },
    )
    assert caixa.status_code == 201
    cx = caixa.json()
    assert cx["ownership_type"] == "pj"
    assert nb["ownership_type"] == "pf"

    current_ym = nb["current_statement_month"]

    # 2. Compra por Valor Total dividida em 3x (R$ 100,00 -> 33,34 + 33,33 + 33,33)
    buy_total = client.post(
        f"/api/cards/{nb['id']}/entries",
        json={
            "description": "Monitor 3x",
            "category_id": cat["id"],
            "amount_mode": "total",
            "amount_cents": 10_000,
            "installment_total": 3,
            "purchased_on": date.today().isoformat(),
            "statement_month": current_ym,
        },
    )
    assert buy_total.status_code == 201
    entries_total = buy_total.json()
    assert len(entries_total) == 3
    assert [e["installment_amount_cents"] for e in entries_total] == [3_334, 3_333, 3_333]
    assert entries_total[0]["statement_month"] == current_ym

    # 3. Compra por Valor da Parcela em 4x R$ 150,00 = R$ 600,00
    buy_parcel = client.post(
        f"/api/cards/{nb['id']}/entries",
        json={
            "description": "Cadeira Escritório",
            "category_id": cat["id"],
            "amount_mode": "installment",
            "amount_cents": 15_000,
            "installment_total": 4,
            "purchased_on": date.today().isoformat(),
            "statement_month": current_ym,
        },
    )
    assert buy_parcel.status_code == 201
    entries_parcel = buy_parcel.json()
    assert len(entries_parcel) == 4
    assert entries_parcel[0]["total_purchase_cents"] == 60_000
    assert all(e["installment_amount_cents"] == 15_000 for e in entries_parcel)

    # Verifica limite consumido: 100 + 600 = 700 -> 70_000; fatura atual = 33,34 + 150,00 = 183,34
    cards = client.get("/api/cards").json()
    nb_after = next(c for c in cards if c["id"] == nb["id"])
    assert nb_after["used_limit_cents"] == 70_000
    assert nb_after["available_limit_cents"] == 430_000
    assert nb_after["current_statement_cents"] == 18_334

    # 4. Integração com PlanningService sem dupla contagem
    client.put(
        "/api/planning/salary",
        json={
            "name": "Salário Principal",
            "amount_cents": 800_000,
            "payday_rule": "manual",
            "target_account_id": acc["id"],
            "reserve_strategy": "surplus",
            "reserve_value": 0,
            "safety_buffer_cents": 0,
        },
    )
    comm = client.post(
        "/api/planning/commitments",
        json={
            "description": "Seguro Notebook",
            "category_id": cat["id"],
            "amount_cents": 5_000,
            "due_day": 10,
            "payment_method": "credit_card",
            "expense_nature": "fixed",
            "credit_card_id": nb["id"],
            "color": "#820AD1",
        },
    ).json()
    assert comm["credit_card_id"] == nb["id"]
    assert comm["credit_card_name"] == "Nubank"

    # Antes de efetivar: fatura real (18_334) + compromisso pendente (5_000) = 23_334
    ov1 = client.get(f"/api/planning/overview?billing_month={current_ym}").json()
    assert ov1["credit_card_total_cents"] == 23_334

    # Ao efetivar compromisso no cartão: entra na fatura sem duplicar (18_334 + 5_000 = 23_334)
    settled_comm = client.post(
        f"/api/planning/commitments/{comm['id']}/settle",
        json={"billing_month": current_ym},
    )
    assert settled_comm.status_code == 200
    assert settled_comm.json()["settled_current_month"] is True
    assert settled_comm.json()["current_month_card_entry_id"] is not None

    ov2 = client.get(f"/api/planning/overview?billing_month={current_ym}").json()
    assert ov2["credit_card_total_cents"] == 23_334
    assert ov2["credit_card_remaining_cents"] == 23_334

    # 5. Pagamento de fatura debita a conta uma única vez e libera limite da competência paga
    stmt_view = client.post(
        f"/api/cards/{nb['id']}/statements/{current_ym}/pay",
        json={"account_id": acc["id"], "paid_on": date.today().isoformat()},
    )
    assert stmt_view.status_code == 200
    assert stmt_view.json()["selected_cycle"]["status"] == "paid"
    assert stmt_view.json()["selected_cycle"]["paid_amount_cents"] == 23_334

    acc_after = client.get(f"/api/accounts/{acc['id']}").json()
    assert acc_after["current_balance_cents"] == 500_000 - 23_334

    # Reserva restante de cartão cai para zero após quitar a fatura atual
    ov3 = client.get(f"/api/planning/overview?billing_month={current_ym}").json()
    assert ov3["credit_card_remaining_cents"] == 0

    # Não permite incluir despesa em fatura já paga nem compra sem categoria
    missing_cat_entry = client.post(
        f"/api/cards/{nb['id']}/entries",
        json={
            "description": "Sem categoria",
            "amount_mode": "total",
            "amount_cents": 2_000,
            "installment_total": 1,
            "purchased_on": date.today().isoformat(),
            "statement_month": current_ym,
        },
    )
    assert missing_cat_entry.status_code == 422

    blocked = client.post(
        f"/api/cards/{nb['id']}/entries",
        json={
            "description": "Item tardio",
            "category_id": cat["id"],
            "amount_mode": "total",
            "amount_cents": 2_000,
            "installment_total": 1,
            "purchased_on": date.today().isoformat(),
            "statement_month": current_ym,
        },
    )
    assert blocked.status_code == 409

    # 6. Valida métricas analíticas estilo Nubank com cores dos cartões
    client.post(
        f"/api/cards/{cx['id']}/entries",
        json={
            "description": "Mercado Caixa",
            "category_id": cat["id"],
            "amount_mode": "total",
            "amount_cents": 12_000,
            "installment_total": 1,
            "purchased_on": date.today().isoformat(),
            "statement_month": current_ym,
        },
    )
    for metric_id in ("credit_card_statement_timeline", "credit_card_limit_usage"):
        res = client.post("/api/analytics/preview", json={"metric": metric_id})
        assert res.status_code == 200, res.text

    # 7. Estorno da fatura + exclusão em grupo do parcelamento
    unpay = client.delete(f"/api/cards/{nb['id']}/statements/{current_ym}/pay")
    assert unpay.status_code == 200
    assert unpay.json()["selected_cycle"]["status"] != "paid"

    acc_restored = client.get(f"/api/accounts/{acc['id']}").json()
    assert acc_restored["current_balance_cents"] == 500_000

    del_group = client.delete(f"/api/cards/entries/{entries_total[0]['id']}?scope=group")
    assert del_group.status_code == 204
    cards_after_del = client.get("/api/cards").json()
    nb_final = next(c for c in cards_after_del if c["id"] == nb["id"])
    assert nb_final["used_limit_cents"] == 65_000  # 60_000 (Cadeira) + 5_000 (Seguro)
