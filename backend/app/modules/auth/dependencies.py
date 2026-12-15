"""Dependências FastAPI para exigência de sessão nas rotas protegidas."""

import hmac

from fastapi import Request

from app.core.config import Settings
from app.core.exceptions import UnauthorizedError
from app.modules.auth.security import AuthRuntimeConfig, verify_session_token


def resolve_authenticated_username(request: Request) -> str | None:
    """Lê e valida o cookie de sessão sem lançar exceção quando ausente."""
    settings: Settings = request.app.state.settings
    runtime: AuthRuntimeConfig = request.app.state.auth_runtime
    if not runtime.enabled:
        return None
    if not runtime.secret_key:
        return None

    token = request.cookies.get(settings.session_cookie_name)
    if not token:
        return None
    return verify_session_token(
        token,
        runtime.secret_key,
        expected_username=runtime.username,
    )


def require_authenticated(request: Request) -> str | None:
    """Exige sessão válida sempre que a autenticação estiver habilitada."""
    runtime: AuthRuntimeConfig = request.app.state.auth_runtime
    if not runtime.enabled:
        return None

    username = resolve_authenticated_username(request)
    if not username or not hmac.compare_digest(username, runtime.username):
        raise UnauthorizedError("Sessão inválida ou expirada. Faça login para continuar.")
    return username
