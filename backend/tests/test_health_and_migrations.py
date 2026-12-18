"""Testes de inicialização, health check, pragmas SQLite e migrações Alembic."""

from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from alembic import command
from app.core.migrations import _build_alembic_config, get_current_revision, get_head_revision


def test_health_endpoint_and_sqlite_pragmas(client: TestClient, db_session: Session) -> None:
    """Verifica /api/health, revisão Alembic, WAL mode e foreign_keys ativos."""
    response = client.get("/api/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["database"] == "ok"
    assert payload["schema_revision"] == get_head_revision()

    journal_mode = db_session.execute(text("PRAGMA journal_mode;")).scalar_one()
    foreign_keys = db_session.execute(text("PRAGMA foreign_keys;")).scalar_one()
    assert str(journal_mode).lower() == "wal"
    assert foreign_keys == 1


def test_initial_schema_tables_created(db_session: Session) -> None:
    """Confirma criação de todas as tabelas financeiras e visuais previstas."""
    inspector = inspect(db_session.bind)
    tables = set(inspector.get_table_names())
    assert {
        "accounts",
        "categories",
        "transactions",
        "dashboards",
        "dashboard_widgets",
        "alembic_version",
    }.issubset(tables)


def test_alembic_downgrade_and_upgrade_roundtrip(tmp_path: Path) -> None:
    """Garante que as migrações aplicam e revertem sem erros em SQLite limpo."""
    db_path = tmp_path / "roundtrip.db"
    cfg = _build_alembic_config(db_path)

    command.upgrade(cfg, "head")
    assert get_current_revision(db_path) == get_head_revision()

    command.check(cfg)

    command.downgrade(cfg, "base")
    assert get_current_revision(db_path) is None

    command.upgrade(cfg, "head")
    assert get_current_revision(db_path) == get_head_revision()


def test_spa_mount_serves_frontend_while_preserving_api_404(tmp_path: Path) -> None:
    """Quando frontend/dist existe, rotas desconhecidas de /api continuam retornando 404."""
    from fastapi.testclient import TestClient as SpaClient

    from app.core.config import Settings
    from app.main import create_app

    dist_dir = tmp_path / "dist"
    dist_dir.mkdir()
    assets_dir = dist_dir / "assets"
    assets_dir.mkdir()
    (assets_dir / "app-abc123.js").write_text("console.log('organizze');", encoding="utf-8")
    (dist_dir / "index.html").write_text(
        "<html><body>Organizze SPA</body></html>", encoding="utf-8"
    )
    (dist_dir / "robots.txt").write_text("User-agent: *\nAllow: /\n", encoding="utf-8")

    settings = Settings(
        database_path=tmp_path / "data" / "finance.db",
        backup_dir=tmp_path / "data" / "backups",
        frontend_dist_dir=dist_dir,
    )
    with SpaClient(create_app(settings)) as spa_client:
        home = spa_client.get("/")
        assert home.status_code == 200
        assert "Organizze SPA" in home.text
        assert home.headers.get("cache-control") == "no-cache"

        asset = spa_client.get("/assets/app-abc123.js")
        assert asset.status_code == 200
        assert asset.headers.get("cache-control") == "public, max-age=31536000, immutable"

        robots = spa_client.get("/robots.txt")
        assert robots.status_code == 200
        assert "User-agent: *" in robots.text

        missing_api = spa_client.get("/api/inexistente")
        assert missing_api.status_code == 404


def test_migration_0005_backfills_legacy_uncategorized_rows_without_losing_data(
    tmp_path: Path,
) -> None:
    """Migração 0005 preenche ownership_type='pf' e atribui 'Outros' a registros antigos nulos."""
    from app.core.database import build_sqlite_engine

    db_path = tmp_path / "legacy.db"
    cfg = _build_alembic_config(db_path)
    command.upgrade(cfg, "0004")

    engine = build_sqlite_engine(db_path)
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO accounts "
                "(name, type, initial_balance_cents, currency, color, is_archived, "
                "created_at, updated_at) "
                "VALUES ('Conta Legada', 'checking', 10000, 'BRL', '#1C3294', 0, "
                "CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
            )
        )
        conn.execute(
            text(
                "INSERT INTO transactions "
                "(account_id, category_id, type, direction, amount_cents, occurred_on, "
                "description, status, created_at, updated_at) "
                "VALUES (1, NULL, 'expense', 'out', 4500, '2026-12-01', "
                "'Despesa antiga', 'settled', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
            )
        )
        conn.execute(
            text(
                "INSERT INTO credit_cards "
                "(name, color, limit_cents, closing_day, due_day, is_archived, "
                "created_at, updated_at) "
                "VALUES ('Cartao Legado', '#820AD1', 200000, 10, 18, 0, "
                "CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)"
            )
        )
    engine.dispose()

    command.upgrade(cfg, "head")

    engine2 = build_sqlite_engine(db_path)
    with engine2.connect() as conn:
        acc_owner = conn.execute(text("SELECT ownership_type FROM accounts WHERE id = 1")).scalar()
        card_owner = conn.execute(
            text("SELECT ownership_type FROM credit_cards WHERE id = 1")
        ).scalar()
        tx_cat_id = conn.execute(text("SELECT category_id FROM transactions WHERE id = 1")).scalar()
        cat_name = conn.execute(
            text("SELECT name FROM categories WHERE id = :id"), {"id": tx_cat_id}
        ).scalar()
    engine2.dispose()

    assert acc_owner == "pf"
    assert card_owner == "pf"
    assert tx_cat_id is not None
    assert cat_name == "Outros"
