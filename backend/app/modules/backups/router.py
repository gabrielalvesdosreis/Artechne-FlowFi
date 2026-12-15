"""Rotas HTTP para criação, listagem, download e restauração de backups."""

from typing import Annotated

from fastapi import APIRouter, Depends, File, Request, Response, UploadFile, status
from fastapi.responses import FileResponse

from app.core.config import Settings
from app.core.database import DatabaseManager
from app.core.exceptions import ValidationError
from app.modules.backups.schemas import BackupInfo, CreateBackupRequest, RestoreResult
from app.modules.backups.service import BackupService

router = APIRouter(prefix="/backups", tags=["backups"])


def get_backup_service(request: Request) -> BackupService:
    """Constrói o serviço de backup com dependências ligadas ao estado da aplicação."""
    db_manager: DatabaseManager = request.app.state.db_manager
    settings: Settings = request.app.state.settings
    return BackupService(db_manager=db_manager, backup_dir=settings.backup_dir)


BackupServiceDep = Annotated[BackupService, Depends(get_backup_service)]


@router.get("", response_model=list[BackupInfo])
def list_backups(service: BackupServiceDep) -> list[BackupInfo]:
    """Lista os backups locais disponíveis ordenados do mais recente para o mais antigo."""
    return service.list_backups()


@router.post("", response_model=BackupInfo, status_code=status.HTTP_201_CREATED)
def create_backup(
    service: BackupServiceDep,
    payload: CreateBackupRequest | None = None,
) -> BackupInfo:
    """Cria um novo snapshot consistente do banco SQLite."""
    label = payload.label if payload else None
    return service.create_backup(label=label)


@router.get("/{filename}/download")
def download_backup(filename: str, service: BackupServiceDep) -> FileResponse:
    """Faz download de um arquivo de backup específico."""
    backup_path = service.get_backup_path(filename)
    return FileResponse(
        path=backup_path,
        media_type="application/vnd.sqlite3",
        filename=backup_path.name,
    )


@router.post("/restore", response_model=RestoreResult)
async def restore_uploaded_backup(
    file: Annotated[UploadFile, File(...)],
    service: BackupServiceDep,
) -> RestoreResult:
    """Valida e restaura o banco a partir de um arquivo .db enviado por upload."""
    if not file.filename or not file.filename.lower().endswith(".db"):
        raise ValidationError("Envie um arquivo com extensão .db.", code="invalid_extension")
    content = await file.read()
    return service.restore_from_bytes(content, source_name=file.filename)


@router.post("/{filename}/restore", response_model=RestoreResult)
def restore_existing_backup(filename: str, service: BackupServiceDep) -> RestoreResult:
    """Restaura o banco a partir de um backup já existente em data/backups/."""
    return service.restore_existing(filename)


@router.delete("/{filename}", status_code=status.HTTP_204_NO_CONTENT)
def delete_backup(filename: str, service: BackupServiceDep) -> Response:
    """Exclui um arquivo de backup armazenado localmente."""
    service.delete_backup(filename)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
