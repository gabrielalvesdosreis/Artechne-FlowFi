"""Testes de integração de contas, categorias, lançamentos, saldos e transferências."""

from fastapi.testclient import TestClient


def test_accounts_crud_balance_calculation_and_archive_protection(client: TestClient) -> None:
    """Valida saldos atual/projetado, PF/PJ, categoria obrigatória e arquivamento."""
    acc_resp = client.post(
        "/api/accounts",
        json={
            "name": "Nubank",
            "type": "checking",
            "ownership_type": "pf",
            "initial_balance_cents": 100_000,
            "color": "#820AD1",
        },
    )
    assert acc_resp.status_code == 201
    account = acc_resp.json()
    assert account["ownership_type"] == "pf"
    assert account["current_balance_cents"] == 100_000
    assert account["projected_balance_cents"] == 100_000

    pj_acc = client.post(
        "/api/accounts",
        json={"name": "Artechne PJ", "type": "checking", "ownership_type": "pj"},
    )
    assert pj_acc.status_code == 201
    assert pj_acc.json()["ownership_type"] == "pj"
    assert len(client.get("/api/accounts?ownership_type=pj").json()) == 1

    cat_inc = client.post(
        "/api/categories",
        json={"name": "Serviços", "kind": "income", "color": "#157A4B"},
    ).json()
    cat_exp = client.post(
        "/api/categories",
        json={"name": "Internet", "kind": "expense", "color": "#0284C7"},
    ).json()

    # Lançamento sem categoria deve ser bloqueado
    missing_cat = client.post(
        "/api/transactions",
        json={
            "account_id": account["id"],
            "type": "expense",
            "amount_cents": 5_000,
            "occurred_on": "2026-12-01",
            "description": "Sem categoria",
        },
    )
    assert missing_cat.status_code == 422

    # Receita efetivada (+500,00) + Despesa pendente (-120,00)
    r1 = client.post(
        "/api/transactions",
        json={
            "account_id": account["id"],
            "category_id": cat_inc["id"],
            "type": "income",
            "amount_cents": 50_000,
            "occurred_on": "2026-12-01",
            "description": "Freelance",
            "status": "settled",
        },
    )
    assert r1.status_code == 201
    assert r1.json()["direction"] == "in"

    r2 = client.post(
        "/api/transactions",
        json={
            "account_id": account["id"],
            "category_id": cat_exp["id"],
            "type": "expense",
            "amount_cents": 12_000,
            "occurred_on": "2026-12-05",
            "description": "Internet futura",
            "status": "pending",
        },
    )
    assert r2.status_code == 201
    assert r2.json()["direction"] == "out"

    clear_cat = client.patch(
        f"/api/transactions/{r2.json()['id']}",
        json={"category_id": None},
    )
    assert clear_cat.status_code == 422

    acc_after = client.get(f"/api/accounts/{account['id']}").json()
    assert acc_after["current_balance_cents"] == 150_000
    assert acc_after["projected_balance_cents"] == 138_000

    # Não permite excluir conta com histórico; arquivar funciona e oculta da listagem padrão
    del_conflict = client.delete(f"/api/accounts/{account['id']}")
    assert del_conflict.status_code == 409
    assert del_conflict.json()["code"] == "account_in_use"

    archived = client.patch(f"/api/accounts/{account['id']}", json={"is_archived": True})
    assert archived.status_code == 200
    assert archived.json()["is_archived"] is True
    assert len(client.get("/api/accounts").json()) == 1
    assert len(client.get("/api/accounts?include_archived=true").json()) == 2


def test_categories_hierarchy_validation_and_kind_matching(client: TestClient) -> None:
    """Valida hierarquia de 2 níveis, bloqueio de tipo divergente e filtro por categoria pai."""
    acc = client.post("/api/accounts", json={"name": "Carteira", "type": "cash"}).json()
    food = client.post(
        "/api/categories",
        json={"name": "Alimentação", "kind": "expense", "color": "#EF4444"},
    ).json()
    salary = client.post(
        "/api/categories",
        json={"name": "Salário", "kind": "income", "color": "#10B981"},
    ).json()

    # Subcategoria válida
    market = client.post(
        "/api/categories",
        json={"name": "Supermercado", "kind": "expense", "parent_id": food["id"]},
    )
    assert market.status_code == 201
    market_id = market.json()["id"]
    assert market.json()["parent_name"] == "Alimentação"

    # Subcategoria de subcategoria (3º nível) deve falhar
    third_level = client.post(
        "/api/categories",
        json={"name": "Hortifruti", "kind": "expense", "parent_id": market_id},
    )
    assert third_level.status_code == 422

    # Subcategoria com tipo diferente do pai deve falhar
    mismatch_parent = client.post(
        "/api/categories",
        json={"name": "Erro", "kind": "income", "parent_id": food["id"]},
    )
    assert mismatch_parent.status_code == 422

    # Despesa usando categoria de receita deve falhar
    wrong_kind_tx = client.post(
        "/api/transactions",
        json={
            "account_id": acc["id"],
            "category_id": salary["id"],
            "type": "expense",
            "amount_cents": 1000,
            "occurred_on": "2026-12-03",
            "description": "Incompatível",
        },
    )
    assert wrong_kind_tx.status_code == 422

    # Lançamento na subcategoria deve aparecer ao filtrar pela categoria pai
    ok_tx = client.post(
        "/api/transactions",
        json={
            "account_id": acc["id"],
            "category_id": market_id,
            "type": "expense",
            "amount_cents": 8_500,
            "occurred_on": "2026-12-03",
            "description": "Compras da semana",
        },
    )
    assert ok_tx.status_code == 201

    by_parent = client.get(f"/api/transactions?category_id={food['id']}").json()
    assert by_parent["total"] == 1
    assert by_parent["items"][0]["category_name"] == "Supermercado"


def test_atomic_transfers_sync_update_and_paired_delete(client: TestClient) -> None:
    """Valida criação atômica, cálculo de saldos, atualização sincronizada e exclusão em par."""
    origin = client.post(
        "/api/accounts",
        json={"name": "Conta Corrente", "type": "checking", "initial_balance_cents": 200_000},
    ).json()
    dest = client.post(
        "/api/accounts",
        json={"name": "Poupança", "type": "savings", "initial_balance_cents": 50_000},
    ).json()

    # Transferência para a mesma conta deve falhar
    same_acc = client.post(
        "/api/transactions/transfers",
        json={
            "source_account_id": origin["id"],
            "destination_account_id": origin["id"],
            "amount_cents": 10_000,
            "occurred_on": "2026-12-04",
            "description": "Inválida",
        },
    )
    assert same_acc.status_code == 422

    tr_resp = client.post(
        "/api/transactions/transfers",
        json={
            "source_account_id": origin["id"],
            "destination_account_id": dest["id"],
            "amount_cents": 40_000,
            "occurred_on": "2026-12-04",
            "description": "Reserva mensal",
        },
    )
    assert tr_resp.status_code == 201
    transfer = tr_resp.json()
    assert transfer["outgoing"]["direction"] == "out"
    assert transfer["outgoing"]["counterpart_account_name"] == "Poupança"
    assert transfer["incoming"]["direction"] == "in"
    assert transfer["incoming"]["counterpart_account_name"] == "Conta Corrente"

    assert client.get(f"/api/accounts/{origin['id']}").json()["current_balance_cents"] == 160_000
    assert client.get(f"/api/accounts/{dest['id']}").json()["current_balance_cents"] == 90_000

    # Atualizar valor via perna de saída deve atualizar também a perna de entrada
    upd = client.patch(
        f"/api/transactions/{transfer['outgoing']['id']}",
        json={"amount_cents": 60_000, "description": "Reserva ajustada"},
    )
    assert upd.status_code == 200
    assert client.get(f"/api/accounts/{origin['id']}").json()["current_balance_cents"] == 140_000
    assert client.get(f"/api/accounts/{dest['id']}").json()["current_balance_cents"] == 110_000

    # Tentar trocar account_id em apenas uma perna deve ser bloqueado
    bad_leg = client.patch(
        f"/api/transactions/{transfer['outgoing']['id']}",
        json={"account_id": dest["id"]},
    )
    assert bad_leg.status_code == 422

    # Excluir qualquer perna deve remover as duas pernas e restaurar os saldos
    del_leg = client.delete(f"/api/transactions/{transfer['incoming']['id']}")
    assert del_leg.status_code == 204
    assert client.get("/api/transactions").json()["total"] == 0
    assert client.get(f"/api/accounts/{origin['id']}").json()["current_balance_cents"] == 200_000
    assert client.get(f"/api/accounts/{dest['id']}").json()["current_balance_cents"] == 50_000
