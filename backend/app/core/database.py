"""Gerenciamento de conexão SQLite, WAL mode, Base ORM e sessões."""

from collections.abc import Generator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from fastapi import Request
from sqlalchemy import DateTime, Engine, MetaData, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker

NAMING_CONVENTION: dict[str, str] = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Classe base para todos os modelos ORM do sistema."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)


def utc_now() -> datetime:
    """Retorna o timestamp atual com fuso UTC explícito."""
    return datetime.now(UTC)


class TimestampMixin:
    """Mixin reutilizável para colunas de auditoria temporal."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
    )


def configure_sqlite_pragmas(dbapi_connection: Any, _connection_record: Any) -> None:
    """Aplica pragmas de integridade e concorrência ao abrir conexões SQLite."""
    cursor = dbapi_connection.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys = ON;")
        cursor.execute("PRAGMA journal_mode = WAL;")
        cursor.execute("PRAGMA synchronous = NORMAL;")
        cursor.execute("PRAGMA busy_timeout = 5000;")
    finally:
        cursor.close()


def configure_sqlite_migration_pragmas(dbapi_connection: Any, _connection_record: Any) -> None:
    """Configura SQLite para DDL em lote do Alembic (batch_alter_table em tabelas referenciadas)."""
    cursor = dbapi_connection.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys = OFF;")
        cursor.execute("PRAGMA journal_mode = WAL;")
        cursor.execute("PRAGMA synchronous = NORMAL;")
        cursor.execute("PRAGMA busy_timeout = 5000;")
    finally:
        cursor.close()


def build_sqlite_engine(database_path: Path, *, enforce_foreign_keys: bool = True) -> Engine:
    """Cria uma engine SQLAlchemy configurada para SQLite local em WAL mode."""
    database_path.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(
        f"sqlite:///{database_path.resolve().as_posix()}",
        connect_args={"check_same_thread": False},
    )
    listener = (
        configure_sqlite_pragmas
        if enforce_foreign_keys
        else configure_sqlite_migration_pragmas
    )
    event.listen(engine, "connect", listener)
    return engine


class DatabaseManager:
    """Encapsula ciclo de vida da engine e pool de sessões para permitir troca/restore seguro."""

    def __init__(self, database_path: Path) -> None:
        self.database_path = database_path
        self.engine = build_sqlite_engine(database_path)
        self.session_factory = sessionmaker(
            bind=self.engine,
            autoflush=False,
            autocommit=False,
            expire_on_commit=False,
        )

    def dispose(self) -> None:
        """Libera todas as conexões abertas (necessário no Windows antes de substituir o .db)."""
        self.engine.dispose()

    def recreate(self) -> None:
        """Fecha a engine atual e recria conexões após operações como restauração de backup."""
        self.dispose()
        self.engine = build_sqlite_engine(self.database_path)
        self.session_factory.configure(bind=self.engine)

    def get_session(self) -> Generator[Session, None, None]:
        """Fornece uma sessão transacional fechada automaticamente ao término da requisição."""
        session = self.session_factory()
        try:
            yield session
        finally:
            session.close()


def get_db(request: Request) -> Generator[Session, None, None]:
    """Dependência FastAPI que obtém a sessão de banco ligada ao estado da aplicação."""
    db_manager: DatabaseManager = request.app.state.db_manager
    yield from db_manager.get_session()
