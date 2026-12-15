"""Helpers programáticos para execução e inspeção de migrações Alembic."""

from pathlib import Path

from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine

from alembic import command
from app.core.config import BACKEND_DIR


def _build_alembic_config(database_path: Path | None = None) -> Config:
    """Cria configuração Alembic apontando para alembic.ini e banco opcional."""
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    if database_path is not None:
        database_path.parent.mkdir(parents=True, exist_ok=True)
        cfg.set_main_option("sqlalchemy.url", f"sqlite:///{database_path.resolve().as_posix()}")
    return cfg


def run_migrations_up_to_head(database_path: Path) -> None:
    """Aplica todas as migrações pendentes até a revisão head no banco especificado."""
    cfg = _build_alembic_config(database_path)
    command.upgrade(cfg, "head")


def get_head_revision() -> str | None:
    """Retorna o identificador da revisão head definida nos scripts do Alembic."""
    cfg = _build_alembic_config()
    script = ScriptDirectory.from_config(cfg)
    return script.get_current_head()


def get_current_revision(database_path: Path) -> str | None:
    """Consulta a revisão Alembic atualmente aplicada no arquivo SQLite."""
    if not database_path.exists():
        return None
    engine = create_engine(f"sqlite:///{database_path.resolve().as_posix()}")
    try:
        with engine.connect() as connection:
            context = MigrationContext.configure(connection)
            return context.get_current_revision()
    finally:
        engine.dispose()
