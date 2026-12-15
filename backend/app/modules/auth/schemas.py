"""Esquemas Pydantic de autenticação e status de sessão."""

from typing import Literal

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    """Credenciais enviadas pelo formulário de entrada."""

    username: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=1, max_length=512)


class AuthStatusResponse(BaseModel):
    """Estado atual da sessão e modo de execução da aplicação."""

    auth_enabled: bool
    authenticated: bool
    username: str | None = None
    env: Literal["local", "production"]
