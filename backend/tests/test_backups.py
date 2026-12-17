"""Testes completos de backup online SQLite, download, validação e restauração."""

import sqlite3
from datetime import date
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.core.migrations import get_head_revision
from app.modules.accounts.models import Account
from app.modules.dashboards.models import Dashboard
from app.modules.transactions.models import Transaction


def _seed_sample_data(db_session: Session) -> None:
    account = Account(name="Conta Seed", type="checking", initial_balance_cents=150_000)
    dashboard = Dashboard(name="Dashboard Principal", is_default=True)
    db_session.add_all([account, dashboard])
    db_session.flush()

    tx = Transaction(
        account_id=account.id,
        type="income",
        direction="in",
        amount_cents=80_000,
        occurred_on=date(2026, 12, 1),
        description="Receita inicial",
    )
    db_session.add(tx)
    db_session.commit()


def test_create_list_download_and_restore_existing_backup(
    client: TestClient,
    db_session: Session,
) -> None:
    """Cria backup em WAL mode, altera banco, restaura e confirma rollback + snapshot prévio."""
    _seed_sample_data(db_session)

    create_resp = client.post("/api/backups", json={"label": "checkpoint_inicial"})
    assert create_resp.status_code == 201
    backup = create_resp.json()
    assert backup["filename"].endswith("_checkpoint_inicial.db")
    assert backup["size_bytes"] > 0
    assert len(backup["sha256"]) == 64
    assert backup["alembic_revision"] == get_head_revision()

    list_resp = client.get("/api/backups")
    assert list_resp.status_code == 200
    assert [item["filename"] for item in list_resp.json()] == [backup["filename"]]

    dl_resp = client.get(f"/api/backups/{backup['filename']}/download")
    assert dl_resp.status_code == 200
    assert dl_resp.content.startswith(b"SQLite format 3\x00")

    # Modifica o banco ativo após o backup para testar restauração real.
    account = db_session.scalar(select(Account).where(Account.name == "Conta Seed"))
    assert account is not None
    db_session.add(
        Transaction(
            account_id=account.id,
            type="expense",
            direction="out",
            amount_cents=12_345,
            occurred_on=date(2026, 12, 6),
            description="Despesa pós-backup",
        )
    )
    dashboard = db_session.scalar(select(Dashboard).where(Dashboard.name == "Dashboard Principal"))
    assert dashboard is not None
    db_session.delete(dashboard)
    db_session.commit()

    restore_resp = client.post(f"/api/backups/{backup['filename']}/restore")
    assert restore_resp.status_code == 200
    restore_data = restore_resp.json()
    assert restore_data["restored_from"] == backup["filename"]
    assert restore_data["schema_revision"] == get_head_revision()
    assert restore_data["safety_snapshot"] is not None
    assert "pre_restore" in restore_data["safety_snapshot"]["filename"]

    # Verifica estado restaurado usando sessão limpa após recriação da engine.
    with client.app.state.db_manager.session_factory() as fresh_session:
        txs = fresh_session.scalars(select(Transaction)).all()
        dashboards = fresh_session.scalars(select(Dashboard)).all()
        journal_mode = fresh_session.execute(text("PRAGMA journal_mode;")).scalar_one()
        foreign_keys = fresh_session.execute(text("PRAGMA foreign_keys;")).scalar_one()

    assert [t.description for t in txs] == ["Receita inicial"]
    assert [d.name for d in dashboards] == ["Dashboard Principal"]
    assert str(journal_mode).lower() == "wal"
    assert foreign_keys == 1


def test_restore_from_uploaded_file_and_reject_invalid_files(
    client: TestClient,
    db_session: Session,
    tmp_path: Path,
) -> None:
    """Valida upload .db legítimo e rejeita extensões inválidas, lixo binário e outro schema."""
    _seed_sample_data(db_session)
    created = client.post("/api/backups", json={"label": "para_upload"}).json()
    downloaded_bytes = client.get(f"/api/backups/{created['filename']}/download").content

    # 1. Extensão inválida
    bad_ext = client.post(
        "/api/backups/restore",
        files={"file": ("notas.txt", b"not a db", "text/plain")},
    )
    assert bad_ext.status_code == 422

    # 2. Conteúdo binário inválido com extensão .db
    bad_bytes = client.post(
        "/api/backups/restore",
        files={"file": ("corrompido.db", b"corrupted payload" * 20, "application/octet-stream")},
    )
    assert bad_bytes.status_code == 400
    assert bad_bytes.json()["code"] == "invalid_sqlite_header"

    # 3. SQLite válido, porém de outro aplicativo (schema incompatível)
    foreign_db = tmp_path / "foreign.db"
    conn = sqlite3.connect(str(foreign_db))
    conn.execute("CREATE TABLE other_app (id INTEGER PRIMARY KEY)")
    conn.commit()
    conn.close()
    foreign_resp = client.post(
        "/api/backups/restore",
        files={"file": ("foreign.db", foreign_db.read_bytes(), "application/octet-stream")},
    )
    assert foreign_resp.status_code == 400
    assert foreign_resp.json()["code"] == "incompatible_schema"

    # 4. Upload válido funciona e mantém dados íntegros
    ok_resp = client.post(
        "/api/backups/restore",
        files={"file": ("upload_valido.db", downloaded_bytes, "application/octet-stream")},
    )
    assert ok_resp.status_code == 200
    assert ok_resp.json()["restored_from"] == "upload_valido.db"


def test_backup_path_traversal_rejected_and_delete_works(client: TestClient) -> None:
    """Impede nomes maliciosos e permite excluir backup existente."""
    resp_invalid = client.delete("/api/backups/..%5Cfinance.db")
    assert resp_invalid.status_code in (404, 422)

    resp_bad_name = client.get("/api/backups/nao_existe.txt/download")
    assert resp_bad_name.status_code == 422

    created = client.post("/api/backups", json={"label": "temporario"}).json()
    del_resp = client.delete(f"/api/backups/{created['filename']}")
    assert del_resp.status_code == 204
    assert client.get("/api/backups").json() == []
