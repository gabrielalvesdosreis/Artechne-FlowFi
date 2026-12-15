"""Esquemas Pydantic do módulo de backups."""

from datetime import datetime

from pydantic import BaseModel, Field


class BackupInfo(BaseModel):
    """Metadados de um arquivo de backup armazenado localmente."""

    filename: str
    size_bytes: int
    sha256: str
    created_at: datetime
    alembic_revision: str | None = None


class CreateBackupRequest(BaseModel):
    """Parâmetros opcionais para nomear um backup manual."""

    label: str | None = Field(default=None, max_length=40)


class RestoreResult(BaseModel):
    """Resultado de uma operação de restauração validada."""

    restored_from: str
    safety_snapshot: BackupInfo | None = None
    schema_revision: str | None = None
