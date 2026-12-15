@echo off
setlocal
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\bootstrap.ps1" %*
if errorlevel 1 (
    echo.
    echo [ERRO] Nao foi possivel iniciar o Artechne Organizze. Verifique a mensagem acima.
    pause
    exit /b 1
)
endlocal
