"""Primitivas criptográficas (biblioteca padrão), cookies assinados e rate limiter."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from collections import defaultdict, deque
from dataclasses import dataclass
from getpass import getpass

from app.core.config import Settings

PBKDF2_ALGORITHM = "sha256"
PBKDF2_ITERATIONS = 600_000
HASH_SCHEME = "pbkdf2_sha256"


def hash_password(password: str, *, iterations: int = PBKDF2_ITERATIONS) -> str:
    """Gera hash PBKDF2-HMAC-SHA256 salgado pronto para ORGANIZZE_ADMIN_PASSWORD_HASH."""
    if not password:
        raise ValueError("A senha não pode ser vazia.")
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        PBKDF2_ALGORITHM,
        password.encode("utf-8"),
        salt,
        iterations,
    )
    salt_b64 = base64.urlsafe_b64encode(salt).decode("ascii")
    digest_b64 = base64.urlsafe_b64encode(digest).decode("ascii")
    return f"{HASH_SCHEME}${iterations}${salt_b64}${digest_b64}"


def is_valid_password_hash(encoded_hash: str) -> bool:
    """Valida a estrutura de um hash gerado por hash_password."""
    parts = encoded_hash.strip().split("$")
    if len(parts) != 4 or parts[0] != HASH_SCHEME:
        return False
    try:
        iterations = int(parts[1])
        salt = base64.urlsafe_b64decode(parts[2].encode("ascii"))
        digest = base64.urlsafe_b64decode(parts[3].encode("ascii"))
    except Exception:
        return False
    return iterations >= 100_000 and len(salt) >= 8 and len(digest) >= 16


def verify_password(password: str, encoded_hash: str) -> bool:
    """Compara senha informada contra o hash salvo em tempo constante."""
    if not password or not is_valid_password_hash(encoded_hash):
        return False
    _, iter_str, salt_b64, digest_b64 = encoded_hash.strip().split("$")
    iterations = int(iter_str)
    salt = base64.urlsafe_b64decode(salt_b64.encode("ascii"))
    expected = base64.urlsafe_b64decode(digest_b64.encode("ascii"))
    actual = hashlib.pbkdf2_hmac(
        PBKDF2_ALGORITHM,
        password.encode("utf-8"),
        salt,
        iterations,
    )
    return hmac.compare_digest(actual, expected)


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(raw: str) -> bytes:
    padding = "=" * (-len(raw) % 4)
    return base64.urlsafe_b64decode((raw + padding).encode("ascii"))


def create_session_token(username: str, secret_key: str, *, ttl_hours: int) -> str:
    """Emite token de sessão assinado com HMAC-SHA256 e expiração em epoch UTC."""
    now = int(time.time())
    payload = {
        "sub": username,
        "iat": now,
        "exp": now + ttl_hours * 3600,
        "v": 1,
    }
    payload_bytes = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    payload_segment = _b64url_encode(payload_bytes)
    signature = hmac.new(
        secret_key.encode("utf-8"),
        payload_segment.encode("ascii"),
        hashlib.sha256,
    ).digest()
    return f"{payload_segment}.{_b64url_encode(signature)}"


def verify_session_token(token: str, secret_key: str, *, expected_username: str) -> str | None:
    """Valida assinatura, expiração e titular do token; retorna usuário ou None."""
    if not token or "." not in token or not secret_key:
        return None
    try:
        payload_segment, sig_segment = token.split(".", 1)
        expected_sig = hmac.new(
            secret_key.encode("utf-8"),
            payload_segment.encode("ascii"),
            hashlib.sha256,
        ).digest()
        provided_sig = _b64url_decode(sig_segment)
        if not hmac.compare_digest(provided_sig, expected_sig):
            return None

        payload = json.loads(_b64url_decode(payload_segment).decode("utf-8"))
        if not isinstance(payload, dict) or payload.get("v") != 1:
            return None

        exp = int(payload.get("exp", 0))
        if exp <= int(time.time()):
            return None

        subject = str(payload.get("sub", ""))
        if not hmac.compare_digest(subject, expected_username):
            return None
        return subject
    except Exception:
        return None


@dataclass(frozen=True)
class AuthRuntimeConfig:
    """Estado de autenticação resolvido no startup do FastAPI."""

    enabled: bool
    username: str
    password_hash: str | None
    secret_key: str | None


def build_auth_runtime(settings: Settings) -> AuthRuntimeConfig:
    """Resolve e valida a configuração efetiva de autenticação no boot."""
    settings.validate_runtime_security()
    if not settings.is_auth_enabled:
        return AuthRuntimeConfig(
            enabled=False,
            username=settings.admin_username,
            password_hash=None,
            secret_key=None,
        )

    configured_hash = (settings.admin_password_hash or "").strip()
    if configured_hash:
        if not is_valid_password_hash(configured_hash):
            raise RuntimeError(
                "ORGANIZZE_ADMIN_PASSWORD_HASH inválido. Gere um hash usando "
                "`uv run python -m app.modules.auth.security`."
            )
        effective_hash = configured_hash
    else:
        effective_hash = hash_password(str(settings.admin_password))

    return AuthRuntimeConfig(
        enabled=True,
        username=settings.admin_username.strip(),
        password_hash=effective_hash,
        secret_key=(settings.secret_key or "").strip(),
    )


class LoginRateLimiter:
    """Limitador simples por janela deslizante em memória contra força bruta."""

    def __init__(self, *, max_attempts: int = 10, window_seconds: int = 300) -> None:
        self._max_attempts = max_attempts
        self._window_seconds = window_seconds
        self._failures: dict[str, deque[float]] = defaultdict(deque)

    def _prune(self, key: str, now: float) -> deque[float]:
        bucket = self._failures[key]
        cutoff = now - self._window_seconds
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        return bucket

    def is_blocked(self, key: str) -> bool:
        """Indica se o cliente atingiu o limite de tentativas na janela atual."""
        bucket = self._prune(key, time.monotonic())
        return len(bucket) >= self._max_attempts

    def record_failure(self, key: str) -> None:
        """Registra uma tentativa inválida de login."""
        now = time.monotonic()
        bucket = self._prune(key, now)
        bucket.append(now)

    def reset(self, key: str) -> None:
        """Limpa o contador do cliente após login bem-sucedido."""
        self._failures.pop(key, None)


if __name__ == "__main__":
    raw = getpass("Digite a senha para gerar ORGANIZZE_ADMIN_PASSWORD_HASH: ")
    confirm = getpass("Confirme a senha: ")
    if raw != confirm:
        raise SystemExit("As senhas não conferem.")
    print(hash_password(raw))
