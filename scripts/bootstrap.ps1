[CmdletBinding()]
param(
    [switch]$Dev,
    [switch]$Rebuild,
    [switch]$PrepareOnly,
    [switch]$NoBrowser
)

$ErrorActionPreference = "Stop"
try {
    [Console]::OutputEncoding = [System.Text.Encoding]::UTF8
} catch {}

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$BackendDir = Join-Path $RepoRoot "backend"
$FrontendDir = Join-Path $RepoRoot "frontend"
$BackendPort = 8000
$AppUrl = "http://127.0.0.1:$BackendPort"

function Refresh-SessionPath {
    $machinePath = [System.Environment]::GetEnvironmentVariable("Path", "Machine")
    $userPath = [System.Environment]::GetEnvironmentVariable("Path", "User")
    $localUv = Join-Path $env:USERPROFILE ".local\bin"
    $nodeDir = "C:\Program Files\nodejs"
    $parts = @($machinePath, $userPath, $localUv, $nodeDir) | Where-Object { $_ -and $_.Trim() -ne "" }
    $env:Path = ($parts -join ";")
}

function Find-UvCommand {
    $cmd = Get-Command uv -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    $fallback = Join-Path $env:USERPROFILE ".local\bin\uv.exe"
    if (Test-Path $fallback) { return $fallback }
    return $null
}

function Find-NpmCommand {
    $cmd = Get-Command npm.cmd -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    $cmd2 = Get-Command npm -ErrorAction SilentlyContinue
    if ($cmd2) { return $cmd2.Source }
    $fallback = "C:\Program Files\nodejs\npm.cmd"
    if (Test-Path $fallback) { return $fallback }
    return $null
}

function Test-PortListening([int]$Port) {
    try {
        $client = New-Object System.Net.Sockets.TcpClient
        $async = $client.BeginConnect("127.0.0.1", $Port, $null, $null)
        $connected = $async.AsyncWaitHandle.WaitOne(350, $false)
        if ($connected -and $client.Connected) {
            $client.EndConnect($async)
            $client.Close()
            return $true
        }
        $client.Close()
    } catch {}
    return $false
}

function Ensure-Prerequisites {
    Refresh-SessionPath
    $uvExe = Find-UvCommand
    $npmExe = Find-NpmCommand

    $missing = @()
    if (-not $uvExe) { $missing += "uv (gerenciador Python)" }
    if (-not $npmExe) { $missing += "Node.js LTS (npm)" }

    if ($missing.Count -gt 0) {
        Write-Host ""
        Write-Host "Pre-requisitos ausentes neste computador:" -ForegroundColor Yellow
        foreach ($item in $missing) {
            Write-Host "  - $item" -ForegroundColor Yellow
        }
        Write-Host ""
        $answer = Read-Host "Permitir download e instalacao automatica das dependencias ausentes? [S/N]"
        if ($answer -notmatch '^(s|sim|y|yes)$') {
            throw "Instalacao cancelada pelo usuario. Instale uv e Node.js LTS manualmente e execute novamente."
        }

        $winget = Get-Command winget -ErrorAction SilentlyContinue
        if (-not $uvExe) {
            Write-Host "[1/2] Instalando uv..." -ForegroundColor Cyan
            if ($winget) {
                & $winget.Source install --id astral-sh.uv -e --accept-package-agreements --accept-source-agreements
            }
            if (-not (Find-UvCommand)) {
                powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://astral.sh/uv/install.ps1 | iex"
            }
        }

        if (-not $npmExe) {
            Write-Host "[2/2] Instalando Node.js LTS..." -ForegroundColor Cyan
            if (-not $winget) {
                throw "winget nao encontrado para instalar o Node.js LTS automaticamente. Baixe em https://nodejs.org/ e execute novamente."
            }
            & $winget.Source install --id OpenJS.NodeJS.LTS -e --accept-package-agreements --accept-source-agreements
            if ($LASTEXITCODE -ne 0) {
                throw "Falha ao instalar Node.js LTS via winget (codigo $LASTEXITCODE)."
            }
        }

        Refresh-SessionPath
        $uvExe = Find-UvCommand
        $npmExe = Find-NpmCommand
        if (-not $uvExe -or -not $npmExe) {
            throw "Ferramentas instaladas, mas ainda nao disponiveis no PATH desta sessao. Feche e abra novamente o iniciar.bat."
        }
    }

    return @{
        Uv = $uvExe
        Npm = $npmExe
    }
}

function Sync-Backend([string]$UvExe, [bool]$RunMigrations) {
    Write-Host "[Backend] Sincronizando ambiente Python e dependencias..." -ForegroundColor Cyan
    Push-Location $BackendDir
    try {
        & $UvExe sync
        if ($LASTEXITCODE -ne 0) { throw "Falha ao executar uv sync." }

        if ($RunMigrations) {
            Write-Host "[Backend] Aplicando migracoes do banco SQLite..." -ForegroundColor Cyan
            & $UvExe run alembic upgrade head
            if ($LASTEXITCODE -ne 0) { throw "Falha ao aplicar migracoes Alembic." }
        }
    } finally {
        Pop-Location
    }
}

function Needs-FrontendInstall {
    $nodeModules = Join-Path $FrontendDir "node_modules"
    if (-not (Test-Path $nodeModules)) { return $true }
    $lockFile = Join-Path $FrontendDir "package-lock.json"
    $stampFile = Join-Path $nodeModules ".package-lock.json"
    if ((Test-Path $lockFile) -and (Test-Path $stampFile)) {
        return (Get-Item $lockFile).LastWriteTimeUtc -gt (Get-Item $stampFile).LastWriteTimeUtc
    }
    return $false
}

function Needs-FrontendBuild {
    if ($Rebuild) { return $true }
    $distIndex = Join-Path $FrontendDir "dist\index.html"
    if (-not (Test-Path $distIndex)) { return $true }

    $distTime = (Get-Item $distIndex).LastWriteTimeUtc
    $srcFiles = Get-ChildItem (Join-Path $FrontendDir "src") -Recurse -File -ErrorAction SilentlyContinue
    $watchFiles = @($srcFiles) + @(
        (Get-Item (Join-Path $FrontendDir "index.html") -ErrorAction SilentlyContinue),
        (Get-Item (Join-Path $FrontendDir "package.json") -ErrorAction SilentlyContinue)
    ) | Where-Object { $_ -ne $null }

    foreach ($file in $watchFiles) {
        if ($file.LastWriteTimeUtc -gt $distTime) {
            return $true
        }
    }
    return $false
}

function Sync-Frontend([string]$NpmExe, [bool]$BuildProd) {
    Push-Location $FrontendDir
    try {
        if (Needs-FrontendInstall) {
            Write-Host "[Frontend] Instalando dependencias Node..." -ForegroundColor Cyan
            $lockFile = Join-Path $FrontendDir "package-lock.json"
            if (Test-Path $lockFile) {
                & $NpmExe ci
            } else {
                & $NpmExe install
            }
            if ($LASTEXITCODE -ne 0) { throw "Falha ao instalar dependencias do frontend." }
        }

        if ($BuildProd -and (Needs-FrontendBuild)) {
            Write-Host "[Frontend] Compilando interface de producao local..." -ForegroundColor Cyan
            & $NpmExe run build
            if ($LASTEXITCODE -ne 0) { throw "Falha ao compilar o frontend." }
        }
    } finally {
        Pop-Location
    }
}

function Wait-ForHealth([string]$Url, [int]$TimeoutSeconds = 30) {
    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        try {
            $resp = Invoke-WebRequest -Uri "$Url/api/health" -UseBasicParsing -TimeoutSec 2
            if ($resp.StatusCode -eq 200) { return $true }
        } catch {}
        Start-Sleep -Milliseconds 400
    }
    return $false
}

$tools = Ensure-Prerequisites
Sync-Backend -UvExe $tools.Uv -RunMigrations (-not $PrepareOnly)
Sync-Frontend -NpmExe $tools.Npm -BuildProd (-not $Dev)

if ($PrepareOnly) {
    Write-Host "[OK] Preparacao concluida." -ForegroundColor Green
    exit 0
}

$uvicornExe = Join-Path $BackendDir ".venv\Scripts\uvicorn.exe"
if (-not (Test-Path $uvicornExe)) {
    throw "Executavel uvicorn nao encontrado em $uvicornExe."
}

if ($Dev) {
    Write-Host "[Dev] Iniciando backend com reload em $AppUrl e Vite em http://127.0.0.1:5173..." -ForegroundColor Green
    $apiProc = Start-Process -FilePath $uvicornExe `
        -ArgumentList "app.main:app --host 127.0.0.1 --port $BackendPort --reload" `
        -WorkingDirectory $BackendDir `
        -PassThru `
        -NoNewWindow
    try {
        [void](Wait-ForHealth -Url $AppUrl -TimeoutSeconds 25)
        if (-not $NoBrowser) {
            Start-Process "http://127.0.0.1:5173"
        }
        Push-Location $FrontendDir
        & $tools.Npm run dev
    } finally {
        if ($apiProc -and -not $apiProc.HasExited) {
            Stop-Process -Id $apiProc.Id -Force -ErrorAction SilentlyContinue
        }
        if ((Get-Location).Path -eq $FrontendDir) { Pop-Location }
    }
    exit 0
}

if (Test-PortListening -Port $BackendPort) {
    Write-Host "[Info] Uma instancia ja esta em execucao em $AppUrl." -ForegroundColor Yellow
    if (-not $NoBrowser) {
        Start-Process $AppUrl
    }
    exit 0
}

Write-Host "[Sistema] Iniciando servidor local em $AppUrl..." -ForegroundColor Green
$serverProc = Start-Process -FilePath $uvicornExe `
    -ArgumentList "app.main:app --host 127.0.0.1 --port $BackendPort" `
    -WorkingDirectory $BackendDir `
    -PassThru `
    -NoNewWindow

try {
    if (-not (Wait-ForHealth -Url $AppUrl -TimeoutSeconds 30)) {
        throw "O servidor nao respondeu em $AppUrl/api/health dentro do tempo esperado."
    }
    Write-Host ""
    Write-Host "==========================================================" -ForegroundColor Green
    Write-Host "  Artechne Organizze ativo em: $AppUrl" -ForegroundColor Green
    Write-Host "  Feche esta janela ou pressione Ctrl+C para encerrar." -ForegroundColor Green
    Write-Host "==========================================================" -ForegroundColor Green
    Write-Host ""

    if (-not $NoBrowser) {
        Start-Process $AppUrl
    }
    Wait-Process -Id $serverProc.Id
} finally {
    if ($serverProc -and -not $serverProc.HasExited) {
        Stop-Process -Id $serverProc.Id -Force -ErrorAction SilentlyContinue
    }
}
