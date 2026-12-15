"""Exceções de domínio e tratamento padronizado na API FastAPI."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


class AppError(Exception):
    """Exceção base de regras de negócio e infraestrutura da aplicação."""

    def __init__(self, detail: str, *, code: str = "app_error", status_code: int = 400) -> None:
        super().__init__(detail)
        self.detail = detail
        self.code = code
        self.status_code = status_code


class NotFoundError(AppError):
    """Recurso solicitado não existe."""

    def __init__(self, detail: str, *, code: str = "not_found") -> None:
        super().__init__(detail, code=code, status_code=404)


class ValidationError(AppError):
    """Erro de validação de regra de negócio."""

    def __init__(self, detail: str, *, code: str = "validation_error") -> None:
        super().__init__(detail, code=code, status_code=422)


class ConflictError(AppError):
    """Conflito de estado ou integridade ao processar a operação."""

    def __init__(self, detail: str, *, code: str = "conflict") -> None:
        super().__init__(detail, code=code, status_code=409)


class UnauthorizedError(AppError):
    """Falha de autenticação ou sessão inválida/expirada."""

    def __init__(
        self,
        detail: str = "Autenticação necessária.",
        *,
        code: str = "unauthorized",
    ) -> None:
        super().__init__(detail, code=code, status_code=401)


class BackupError(AppError):
    """Falha na criação, validação ou restauração de backup SQLite."""

    def __init__(self, detail: str, *, code: str = "backup_error", status_code: int = 400) -> None:
        super().__init__(detail, code=code, status_code=status_code)


def register_exception_handlers(app: FastAPI) -> None:
    """Registra manipuladores globais de exceções de domínio no FastAPI."""

    @app.exception_handler(AppError)
    async def handle_app_error(_request: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail, "code": exc.code},
        )
