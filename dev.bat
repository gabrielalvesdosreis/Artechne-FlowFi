@echo off
setlocal
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\bootstrap.ps1" -Dev %*
if errorlevel 1 (
    echo.
    echo [ERRO] Falha ao iniciar o modo de desenvolvimento.
    pause
    exit /b 1
)
endlocal
