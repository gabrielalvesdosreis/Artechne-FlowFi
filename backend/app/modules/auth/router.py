"""Rotas HTTP para consulta de sessão, login e logout por cookie HttpOnly."""

import hmac

from fastapi import APIRouter, Request, Response

from app.core.config import Settings
from app.core.exceptions import AppError, UnauthorizedError
from app.modules.auth.dependencies import resolve_authenticated_username
from app.modules.auth.schemas import AuthStatusResponse, LoginRequest
from app.modules.auth.security import (
    AuthRuntimeConfig,
    LoginRateLimiter,
    create_session_token,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["auth"])


def _client_rate_key(request: Request) -> str:
    forwarded_for = request.headers.get("x-forwarded-for", "").strip()
    if forwarded_for:
        return forwarded_for.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


@router.get("/status", response_model=AuthStatusResponse)
def get_auth_status(request: Request) -> AuthStatusResponse:
    """Informa ao frontend se a autenticação está ativa e se há sessão válida."""
    settings: Settings = request.app.state.settings
    runtime: AuthRuntimeConfig = request.app.state.auth_runtime
    if not runtime.enabled:
        return AuthStatusResponse(
            auth_enabled=False,
            authenticated=True,
            username="local",
            env=settings.env,
        )

    username = resolve_authenticated_username(request)
    return AuthStatusResponse(
        auth_enabled=True,
        authenticated=username is not None,
        username=username,
        env=settings.env,
    )


@router.post("/login", response_model=AuthStatusResponse)
def login(payload: LoginRequest, request: Request, response: Response) -> AuthStatusResponse:
    """Autentica o usuário administrativo e grava cookie HttpOnly assinado."""
    settings: Settings = request.app.state.settings
    runtime: AuthRuntimeConfig = request.app.state.auth_runtime

    if not runtime.enabled:
        return AuthStatusResponse(
            auth_enabled=False,
            authenticated=True,
            username="local",
            env=settings.env,
        )

    limiter: LoginRateLimiter = request.app.state.login_rate_limiter
    client_key = _client_rate_key(request)
    if limiter.is_blocked(client_key):
        raise AppError(
            "Muitas tentativas de login inválidas. Aguarde alguns minutos e tente novamente.",
            code="rate_limited",
            status_code=429,
        )

    valid_user = hmac.compare_digest(payload.username.strip(), runtime.username)
    valid_pass = runtime.password_hash is not None and verify_password(
        payload.password, runtime.password_hash
    )
    if not (valid_user and valid_pass) or not runtime.secret_key:
        limiter.record_failure(client_key)
        raise UnauthorizedError("Usuário ou senha inválidos.", code="invalid_credentials")

    limiter.reset(client_key)
    token = create_session_token(
        runtime.username,
        runtime.secret_key,
        ttl_hours=settings.session_ttl_hours,
    )
    response.set_cookie(
        key=settings.session_cookie_name,
        value=token,
        max_age=settings.session_ttl_hours * 3600,
        httponly=True,
        secure=settings.is_cookie_secure,
        samesite="lax",
        path="/",
    )
    return AuthStatusResponse(
        auth_enabled=True,
        authenticated=True,
        username=runtime.username,
        env=settings.env,
    )


@router.post("/logout", response_model=AuthStatusResponse)
def logout(request: Request, response: Response) -> AuthStatusResponse:
    """Encerra a sessão removendo o cookie HttpOnly."""
    settings: Settings = request.app.state.settings
    runtime: AuthRuntimeConfig = request.app.state.auth_runtime
    response.delete_cookie(
        key=settings.session_cookie_name,
        httponly=True,
        secure=settings.is_cookie_secure,
        samesite="lax",
        path="/",
    )
    return AuthStatusResponse(
        auth_enabled=runtime.enabled,
        authenticated=not runtime.enabled,
        username=None if runtime.enabled else "local",
        env=settings.env,
    )
