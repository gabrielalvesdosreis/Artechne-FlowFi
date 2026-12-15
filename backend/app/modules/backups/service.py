"""Serviço de backup online e restauração segura para SQLite em WAL mode."""

import hashlib
import re
import sqlite3
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from app.core.database import DatabaseManager
from app.core.exceptions import BackupError, NotFoundError, ValidationError
from app.core.migrations import get_current_revision, run_migrations_up_to_head
from app.modules.backups.schemas import BackupInfo, RestoreResult

SQLITE_MAGIC_HEADER = b"SQLite format 3\x00"
SAFE_FILENAME_RE = re.compile(r"^[A-Za-z0-9._-]+\.db$")
UNSAFE_LABEL_RE = re.compile(r"[^A-Za-z0-9_-]+")
REQUIRED_TABLES = frozenset(
    {
        "alembic_version",
        "accounts",
        "categories",
        "transactions",
        "dashboards",
        "dashboard_widgets",
    }
)


def _compute_sha256(file_path: Path) -> str:
    """Calcula hash SHA-256 em blocos para evitar carregar arquivos grandes na memória."""
    digest = hashlib.sha256()
    with file_path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _sanitize_label(label: str | None) -> str:
    """Normaliza rótulo opcional do backup para uso seguro em nomes de arquivo."""
    if not label:
        return ""
    cleaned = UNSAFE_LABEL_RE.sub("_", label.strip()).strip("_-")
    return cleaned[:40]


def _copy_sqlite_online(source_path: Path, destination_path: Path) -> None:
    """Realiza cópia consistente usando a API online de backup do SQLite."""
    destination_path.parent.mkdir(parents=True, exist_ok=True)
    src_conn = sqlite3.connect(str(source_path))
    dst_conn = sqlite3.connect(str(destination_path))
    try:
        src_conn.backup(dst_conn)
    finally:
        dst_conn.close()
        src_conn.close()


class BackupService:
    """Gerencia criação, listagem, validação e restauração de snapshots SQLite."""

    def __init__(self, db_manager: DatabaseManager, backup_dir: Path) -> None:
        self.db_manager = db_manager
        self.database_path = db_manager.database_path
        self.backup_dir = backup_dir
        self.backup_dir.mkdir(parents=True, exist_ok=True)

    def _resolve_backup_file(self, filename: str) -> Path:
        """Valida nome do arquivo para impedir path traversal e garante extensão .db."""
        if Path(filename).name != filename or not SAFE_FILENAME_RE.match(filename):
            raise ValidationError("Nome de arquivo de backup inválido.", code="invalid_filename")

        resolved_dir = self.backup_dir.resolve()
        candidate = (resolved_dir / filename).resolve()
        if candidate.parent != resolved_dir:
            raise ValidationError("Caminho de backup fora do diretório permitido.")
        return candidate

    def _build_backup_info(self, file_path: Path) -> BackupInfo:
        """Extrai metadados e revisão Alembic de um arquivo de backup existente."""
        stat = file_path.stat()
        revision = self._read_alembic_revision(file_path)
        return BackupInfo(
            filename=file_path.name,
            size_bytes=stat.st_size,
            sha256=_compute_sha256(file_path),
            created_at=datetime.fromtimestamp(stat.st_mtime, tz=UTC),
            alembic_revision=revision,
        )

    @staticmethod
    def _read_alembic_revision(db_path: Path) -> str | None:
        """Lê a revisão atual na tabela alembic_version sem modificar o arquivo."""
        try:
            conn = sqlite3.connect(f"file:{db_path.resolve().as_posix()}?mode=ro", uri=True)
            try:
                row = conn.execute("SELECT version_num FROM alembic_version LIMIT 1").fetchone()
                return str(row[0]) if row else None
            finally:
                conn.close()
        except sqlite3.Error:
            return None

    @staticmethod
    def _validate_candidate_sqlite(candidate_path: Path) -> str:
        """Valida assinatura binária, integridade SQLite e presença das tabelas do sistema."""
        if not candidate_path.exists() or candidate_path.stat().st_size < len(SQLITE_MAGIC_HEADER):
            raise BackupError("Arquivo de backup vazio ou inexistente.", code="invalid_backup")

        with candidate_path.open("rb") as handle:
            if handle.read(len(SQLITE_MAGIC_HEADER)) != SQLITE_MAGIC_HEADER:
                raise BackupError(
                    "O arquivo enviado não é um banco SQLite válido.",
                    code="invalid_sqlite_header",
                )

        try:
            conn = sqlite3.connect(
                f"file:{candidate_path.resolve().as_posix()}?mode=ro",
                uri=True,
            )
            try:
                integrity = conn.execute("PRAGMA integrity_check;").fetchone()
                if not integrity or integrity[0] != "ok":
                    raise BackupError(
                        "Falha na verificação de integridade do backup.",
                        code="corrupted_backup",
                    )

                tables = {
                    row[0]
                    for row in conn.execute(
                        "SELECT name FROM sqlite_master WHERE type='table'"
                    ).fetchall()
                }
                if not REQUIRED_TABLES.issubset(tables):
                    raise BackupError(
                        "O arquivo SQLite não pertence ao schema deste sistema financeiro.",
                        code="incompatible_schema",
                    )

                revision_row = conn.execute(
                    "SELECT version_num FROM alembic_version LIMIT 1"
                ).fetchone()
                if not revision_row or not revision_row[0]:
                    raise BackupError(
                        "Backup sem revisão de migração Alembic registrada.",
                        code="missing_alembic_revision",
                    )
                return str(revision_row[0])
            finally:
                conn.close()
        except sqlite3.Error as exc:
            raise BackupError(
                f"Não foi possível abrir o arquivo de backup SQLite: {exc}",
                code="sqlite_open_error",
            ) from exc

    def _next_backup_filename(self, label: str | None) -> Path:
        """Gera nome único com timestamp evitando colisão em execuções consecutivas."""
        stamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
        clean_label = _sanitize_label(label)
        suffix = f"_{clean_label}" if clean_label else ""
        candidate = self.backup_dir / f"finance_{stamp}{suffix}.db"
        counter = 1
        while candidate.exists():
            candidate = self.backup_dir / f"finance_{stamp}{suffix}_{counter}.db"
            counter += 1
        return candidate

    def create_backup(self, label: str | None = None) -> BackupInfo:
        """Gera um snapshot consistente do banco atual em data/backups/."""
        if not self.database_path.exists():
            raise BackupError("Banco de dados principal ainda não foi inicializado.")

        destination = self._next_backup_filename(label)
        _copy_sqlite_online(self.database_path, destination)
        return self._build_backup_info(destination)

    def list_backups(self) -> list[BackupInfo]:
        """Lista todos os backups .db ordenados do mais recente para o mais antigo."""
        files = sorted(
            (p for p in self.backup_dir.glob("*.db") if p.is_file()),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        return [self._build_backup_info(path) for path in files]

    def get_backup_path(self, filename: str) -> Path:
        """Retorna o caminho validado de um backup existente para download."""
        path = self._resolve_backup_file(filename)
        if not path.exists():
            raise NotFoundError(f"Backup '{filename}' não encontrado.")
        return path

    def delete_backup(self, filename: str) -> None:
        """Remove um arquivo de backup específico."""
        path = self.get_backup_path(filename)
        path.unlink()

    def _cleanup_wal_sidecars(self) -> None:
        """Remove arquivos auxiliares -wal e -shm após fechar todas as conexões."""
        for suffix in ("-wal", "-shm"):
            sidecar = Path(f"{self.database_path}{suffix}")
            if sidecar.exists():
                sidecar.unlink()

    def restore_from_file(self, source_path: Path, *, source_name: str) -> RestoreResult:
        """Valida backup, cria snapshot pré-restauração e substitui o banco ativo."""
        self._validate_candidate_sqlite(source_path)

        safety_snapshot: BackupInfo | None = None
        if self.database_path.exists() and self.database_path.stat().st_size > 0:
            safety_snapshot = self.create_backup(label="pre_restore")

        # Libera handles do pool SQLAlchemy (obrigatório no Windows antes de sobrescrever o .db).
        self.db_manager.dispose()
        try:
            self._cleanup_wal_sidecars()
            _copy_sqlite_online(source_path, self.database_path)
            self._cleanup_wal_sidecars()
        finally:
            self.db_manager.recreate()

        run_migrations_up_to_head(self.database_path)
        current_revision = get_current_revision(self.database_path)
        return RestoreResult(
            restored_from=source_name,
            safety_snapshot=safety_snapshot,
            schema_revision=current_revision,
        )

    def restore_existing(self, filename: str) -> RestoreResult:
        """Restaura o banco ativo a partir de um backup já armazenado em data/backups/."""
        path = self.get_backup_path(filename)
        return self.restore_from_file(path, source_name=filename)

    def restore_from_bytes(self, content: bytes, *, source_name: str) -> RestoreResult:
        """Valida e restaura um arquivo de backup enviado via upload."""
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as temp_file:
            temp_path = Path(temp_file.name)
            temp_file.write(content)

        try:
            return self.restore_from_file(temp_path, source_name=source_name)
        finally:
            if temp_path.exists():
                temp_path.unlink()
