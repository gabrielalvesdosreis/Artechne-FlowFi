"""Entrypoint de container: ajusta permissoes de /app/data e executa uvicorn sem root."""

from __future__ import annotations

import os
import sys
from pathlib import Path


def _chown_recursive(path: Path, uid: int, gid: int) -> None:
    if not path.exists():
        return
    os.chown(path, uid, gid)
    for root, dirs, files in os.walk(path):
        root_path = Path(root)
        for name in dirs:
            os.chown(root_path / name, uid, gid)
        for name in files:
            os.chown(root_path / name, uid, gid)


def _env(suffix: str, default: str) -> str:
    """Resolve variável FLOWFI_* com fallback automático para o prefixo legado ORGANIZZE_*."""
    return (
        os.environ.get(f"FLOWFI_{suffix}")
        or os.environ.get(f"ORGANIZZE_{suffix}")
        or default
    )


def main() -> None:
    data_dir = Path("/app/data")
    backup_dir = data_dir / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)

    if os.name != "nt" and os.geteuid() == 0:
        import pwd

        target_user = _env("RUN_USER", "appuser")
        pw = pwd.getpwnam(target_user)
        _chown_recursive(data_dir, pw.pw_uid, pw.pw_gid)
        os.setgid(pw.pw_gid)
        os.setuid(pw.pw_uid)

    args = sys.argv[1:]
    if not args:
        host = _env("APP_HOST", "0.0.0.0")
        port = _env("APP_PORT", "8000")
        args = [
            "uvicorn",
            "app.main:app",
            "--host",
            host,
            "--port",
            port,
            "--workers",
            "1",
            "--proxy-headers",
            "--forwarded-allow-ips=*",
        ]

    os.execvp(args[0], args)


if __name__ == "__main__":
    main()
