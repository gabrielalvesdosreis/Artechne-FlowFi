"""Configurações locais e de produção da aplicação."""

import json
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, field_validator
from pydantic_settings import (
    BaseSettings,
    DotEnvSettingsSource,
    EnvSettingsSource,
    NoDecode,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
)

REPO_ROOT = Path(__file__).resolve().parents[3]
BACKEND_DIR = REPO_ROOT / "backend"


class Settings(BaseSettings):
    """Configurações da aplicação com padrões locais zero-config e validação em produção."""

    env: Literal["local", "production"] = "local"
    app_name: str = "Artechne FlowFi"
    app_version: str = "0.5.1"
    app_host: str = "127.0.0.1"
    app_port: int = 8000

    database_path: Path = REPO_ROOT / "data" / "finance.db"
    backup_dir: Path = REPO_ROOT / "data" / "backups"
    frontend_dist_dir: Path = REPO_ROOT / "frontend" / "dist"

    auto_migrate: bool = True
    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: [
            "http://127.0.0.1:5173",
            "http://localhost:5173",
        ]
    )

    auth_enabled: bool | None = None
    admin_username: str = "admin"
    admin_password: str | None = None
    admin_password_hash: str | None = None
    secret_key: str | None = None
    session_cookie_name: str = "artechne_flowfi_session"
    session_ttl_hours: int = Field(default=168, ge=1, le=720)
    cookie_secure: bool | None = None

    model_config = SettingsConfigDict(
        env_prefix="FLOWFI_",
        env_file=REPO_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        """Prioriza variáveis FLOWFI_* e mantém fallback automático para ORGANIZZE_*."""
        legacy_env = EnvSettingsSource(settings_cls, env_prefix="ORGANIZZE_")
        legacy_dotenv = DotEnvSettingsSource(
            settings_cls,
            env_file=REPO_ROOT / ".env",
            env_file_encoding="utf-8",
            env_prefix="ORGANIZZE_",
        )
        return (
            init_settings,
            env_settings,
            legacy_env,
            dotenv_settings,
            legacy_dotenv,
            file_secret_settings,
        )

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: object) -> list[str]:
        """Aceita lista Python, JSON array ou string separada por vírgula (padrão Coolify)."""
        if value is None:
            return []
        if isinstance(value, str):
            raw = value.strip()
            if not raw:
                return []
            if raw.startswith("["):
                parsed = json.loads(raw)
                if not isinstance(parsed, list):
                    raise ValueError("FLOWFI_CORS_ORIGINS JSON deve ser uma lista.")
                return [str(item).strip() for item in parsed if str(item).strip()]
            return [item.strip() for item in raw.split(",") if item.strip()]
        if isinstance(value, (list, tuple, set)):
            return [str(item).strip() for item in value if str(item).strip()]
        raise ValueError("Formato inválido para FLOWFI_CORS_ORIGINS.")

    @property
    def is_auth_enabled(self) -> bool:
        """Indica se a proteção por login está ativa (obrigatória em production)."""
        if self.auth_enabled is not None:
            return self.auth_enabled
        return self.env == "production"

    @property
    def is_cookie_secure(self) -> bool:
        """Exige HTTPS no cookie de sessão por padrão em modo produção."""
        if self.cookie_secure is not None:
            return self.cookie_secure
        return self.env == "production"

    @property
    def database_url(self) -> str:
        """Retorna a URL SQLAlchemy para o arquivo SQLite configurado."""
        return f"sqlite:///{self.database_path.resolve().as_posix()}"

    def validate_runtime_security(self) -> None:
        """Impede subida insegura (fail-closed) quando autenticação está ativada."""
        if not self.is_auth_enabled:
            return

        secret = (self.secret_key or "").strip()
        if len(secret) < 32:
            raise RuntimeError(
                "Configuração inválida para modo autenticado: defina FLOWFI_SECRET_KEY "
                "com pelo menos 32 caracteres aleatórios."
            )

        has_hash = bool((self.admin_password_hash or "").strip())
        has_plain = bool((self.admin_password or "").strip())
        if not (has_hash or has_plain):
            raise RuntimeError(
                "Configuração inválida para modo autenticado: defina FLOWFI_ADMIN_PASSWORD_HASH "
                "ou FLOWFI_ADMIN_PASSWORD no ambiente."
            )

        if not self.admin_username.strip():
            raise RuntimeError("FLOWFI_ADMIN_USERNAME não pode estar vazio.")

    def ensure_directories(self) -> None:
        """Garante a existência das pastas locais de banco e backups."""
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self.backup_dir.mkdir(parents=True, exist_ok=True)
