"""Testes do módulo de autenticação, proteção de rotas em produção e fail-closed."""

from pathlib import Path

import pytest
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from app.modules.auth.dependencies import require_authenticated
from app.modules.auth.security import (
    create_session_token,
    hash_password,
    verify_session_token,
)

STRONG_SECRET = "0123456789abcdef0123456789abcdef0123456789abcdef"


def _prod_settings(
    tmp_path: Path,
    *,
    password_hash: str | None = None,
    plain_password: str | None = None,
) -> Settings:
    return Settings(
        env="production",
        database_path=tmp_path / "data" / "finance.db",
        backup_dir=tmp_path / "data" / "backups",
        frontend_dist_dir=tmp_path / "dist",
        secret_key=STRONG_SECRET,
        admin_username="gabriel",
        admin_password_hash=password_hash,
        admin_password=plain_password,
        cookie_secure=False,
    )


def test_cors_origins_accepts_comma_separated_and_json_formats(tmp_path: Path) -> None:
    s1 = Settings(
        database_path=tmp_path / "a.db",
        backup_dir=tmp_path / "b",
        cors_origins="https://flowfi.netclouddev.net, https://netclouddev.net",
    )
    assert s1.cors_origins == [
        "https://flowfi.netclouddev.net",
        "https://netclouddev.net",
    ]

    s2 = Settings(
        database_path=tmp_path / "c.db",
        backup_dir=tmp_path / "d",
        cors_origins='["https://flowfi.netclouddev.net"]',
    )
    assert s2.cors_origins == ["https://flowfi.netclouddev.net"]


def test_settings_accepts_flowfi_and_legacy_organizze_env_prefixes(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ORGANIZZE_CORS_ORIGINS", "https://legacy.netclouddev.net")
    monkeypatch.setenv("ORGANIZZE_ADMIN_USERNAME", "gabriel_legado")
    monkeypatch.delenv("FLOWFI_CORS_ORIGINS", raising=False)
    monkeypatch.delenv("FLOWFI_ADMIN_USERNAME", raising=False)

    from_legacy = Settings(
        database_path=tmp_path / "legacy.db",
        backup_dir=tmp_path / "legacy_backups",
    )
    assert from_legacy.cors_origins == ["https://legacy.netclouddev.net"]
    assert from_legacy.admin_username == "gabriel_legado"

    monkeypatch.setenv("FLOWFI_ADMIN_USERNAME", "gabriel_flowfi")
    overridden = Settings(
        database_path=tmp_path / "override.db",
        backup_dir=tmp_path / "override_backups",
    )
    assert overridden.admin_username == "gabriel_flowfi"
    assert overridden.cors_origins == ["https://legacy.netclouddev.net"]


def test_production_mode_fails_closed_without_valid_secrets(tmp_path: Path) -> None:
    with pytest.raises(RuntimeError, match="FLOWFI_SECRET_KEY"):
        create_app(
            Settings(
                env="production",
                database_path=tmp_path / "a.db",
                backup_dir=tmp_path / "b",
                secret_key="curta",
                admin_password="segura",
            )
        )

    with pytest.raises(RuntimeError, match="FLOWFI_ADMIN_PASSWORD"):
        create_app(
            Settings(
                env="production",
                database_path=tmp_path / "a.db",
                backup_dir=tmp_path / "b",
                secret_key=STRONG_SECRET,
            )
        )

    with pytest.raises(RuntimeError, match="FLOWFI_ADMIN_PASSWORD_HASH inválido"):
        create_app(
            _prod_settings(tmp_path, password_hash="formato-invalido"),
        )


def test_every_non_auth_api_route_enforces_authentication(tmp_path: Path) -> None:
    pw_hash = hash_password("SenhaForte123!", iterations=100_000)
    app = create_app(_prod_settings(tmp_path, password_hash=pw_hash))

    public_allowed = {"/api/health", "/api/auth/status", "/api/auth/login", "/api/auth/logout"}
    unprotected: list[str] = []

    for route in app.routes:
        if not isinstance(route, APIRoute):
            continue
        if not route.path.startswith("/api/"):
            continue
        if route.path in public_allowed:
            continue
        deps = [dep.call for dep in route.dependant.dependencies]
        if require_authenticated not in deps:
            unprotected.append(route.path)

    assert unprotected == [], f"Rotas /api sem proteção encontrada(s): {unprotected}"


def test_local_mode_allows_direct_access_without_login(client: TestClient) -> None:
    status_res = client.get("/api/auth/status")
    assert status_res.status_code == 200
    assert status_res.json() == {
        "auth_enabled": False,
        "authenticated": True,
        "username": "local",
        "env": "local",
    }
    assert client.get("/api/accounts").status_code == 200


def test_production_auth_login_cookie_logout_and_rate_limit(tmp_path: Path) -> None:
    pw_hash = hash_password("SenhaSegura!2026", iterations=100_000)
    app = create_app(_prod_settings(tmp_path, password_hash=pw_hash))

    with TestClient(app) as client:
        assert client.get("/api/health").status_code == 200

        status_before = client.get("/api/auth/status")
        assert status_before.status_code == 200
        assert status_before.json() == {
            "auth_enabled": True,
            "authenticated": False,
            "username": None,
            "env": "production",
        }

        assert client.get("/api/accounts").status_code == 401
        assert client.get("/api/dashboards").status_code == 401
        assert client.get("/api/backups").status_code == 401

        bad_login = client.post(
            "/api/auth/login",
            json={"username": "gabriel", "password": "errada"},
        )
        assert bad_login.status_code == 401

        ok_login = client.post(
            "/api/auth/login",
            json={"username": "gabriel", "password": "SenhaSegura!2026"},
        )
        assert ok_login.status_code == 200
        assert ok_login.json()["authenticated"] is True
        assert ok_login.json()["username"] == "gabriel"

        assert client.get("/api/accounts").status_code == 200
        assert client.get("/api/auth/status").json()["authenticated"] is True

        logout_res = client.post("/api/auth/logout")
        assert logout_res.status_code == 200
        assert logout_res.json()["authenticated"] is False
        assert client.get("/api/accounts").status_code == 401

        for _ in range(10):
            res = client.post(
                "/api/auth/login",
                json={"username": "gabriel", "password": "errada"},
            )
            assert res.status_code == 401

        blocked = client.post(
            "/api/auth/login",
            json={"username": "gabriel", "password": "SenhaSegura!2026"},
        )
        assert blocked.status_code == 429


def test_session_token_rejects_tampering_and_expiration() -> None:
    token = create_session_token("gabriel", STRONG_SECRET, ttl_hours=1)
    assert verify_session_token(token, STRONG_SECRET, expected_username="gabriel") == "gabriel"
    assert verify_session_token(token, "wrong-secret" * 4, expected_username="gabriel") is None
    assert verify_session_token(token, STRONG_SECRET, expected_username="other") is None

    expired = create_session_token("gabriel", STRONG_SECRET, ttl_hours=-1)
    assert verify_session_token(expired, STRONG_SECRET, expected_username="gabriel") is None
