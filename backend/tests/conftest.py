"""Fixtures compartilhadas com banco SQLite temporário e isolado por teste."""

from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.main import create_app


@pytest.fixture()
def test_settings(tmp_path: Path) -> Settings:
    """Configura diretórios isolados em tmp_path sem tocar em data/ real."""
    return Settings(
        database_path=tmp_path / "data" / "finance.db",
        backup_dir=tmp_path / "data" / "backups",
        frontend_dist_dir=tmp_path / "frontend_dist",
        auto_migrate=True,
    )


@pytest.fixture()
def client(test_settings: Settings) -> Generator[TestClient, None, None]:
    """Cliente HTTP de teste com ciclo lifespan (migrações + dispose) completo."""
    app = create_app(test_settings)
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def db_session(client: TestClient) -> Generator[Session, None, None]:
    """Sessão SQLAlchemy ligada ao DatabaseManager do app de teste."""
    yield from client.app.state.db_manager.get_session()
