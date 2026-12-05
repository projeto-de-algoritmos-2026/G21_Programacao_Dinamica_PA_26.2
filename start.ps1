<#
.SYNOPSIS
  Inicia o PetQuest com um unico comando: configura dependencias, sobe o servidor e abre no navegador.
#>
param(
    [int]$Port = 5000,
    [switch]$NoBrowser
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

$PidFile = Join-Path $ProjectRoot ".petquest.pid"
$LogFile = Join-Path $ProjectRoot "petquest.log"
$ErrFile = Join-Path $ProjectRoot "petquest.err.log"
$Url = "http://127.0.0.1:$Port"

# 1. Verifica se ja existe uma instancia em execucao
if (Test-Path $PidFile) {
    $existingPid = (Get-Content $PidFile -ErrorAction SilentlyContinue | Select-Object -First 1)
    if ($existingPid -and (Get-Process -Id $existingPid -ErrorAction SilentlyContinue)) {
        Write-Host "[PetQuest] O servidor ja esta em execucao (PID $existingPid) em $Url" -ForegroundColor Green
        if (-not $NoBrowser) {
            Start-Process $Url
        }
        exit 0
    }
    Remove-Item $PidFile -Force -ErrorAction SilentlyContinue
}

# 2. Localiza Python 3
$PythonCmd = $null
foreach ($candidate in @("python", "python3", "py")) {
    if (Get-Command $candidate -ErrorAction SilentlyContinue) {
        $PythonCmd = $candidate
        break
    }
}
if (-not $PythonCmd) {
    Write-Host "[PetQuest] Erro: Python 3 nao encontrado no PATH. Instale o Python 3.11+ e tente novamente." -ForegroundColor Red
    exit 1
}

# 3. Cria e prepara ambiente virtual local (.venv)
$VenvDir = Join-Path $ProjectRoot ".venv"
$VenvPython = Join-Path $VenvDir "Scripts\python.exe"

if (-not (Test-Path $VenvPython)) {
    Write-Host "[PetQuest] Criando ambiente virtual local (.venv)..." -ForegroundColor Cyan
    if ($PythonCmd -eq "py") {
        & py -3 -m venv $VenvDir
    } else {
        & $PythonCmd -m venv $VenvDir
    }
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[PetQuest] Falha ao criar ambiente virtual." -ForegroundColor Red
        exit 1
    }
}

# 4. Verifica e instala dependencias automaticamente
$hasFlask = $false
try {
    & $VenvPython -c "import flask" 2>$null
    if ($LASTEXITCODE -eq 0) { $hasFlask = $true }
} catch {
    $hasFlask = $false
}

if (-not $hasFlask) {
    Write-Host "[PetQuest] Instalando dependencias de requirements.txt..." -ForegroundColor Cyan
    & $VenvPython -m pip install --upgrade pip --quiet
    & $VenvPython -m pip install -r (Join-Path $ProjectRoot "requirements.txt") --quiet
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[PetQuest] Falha ao instalar dependencias." -ForegroundColor Red
        exit 1
    }
}

# 5. Inicia o servidor Flask em segundo plano
Write-Host "[PetQuest] Iniciando servidor em $Url ..." -ForegroundColor Cyan
$proc = Start-Process `
    -FilePath $VenvPython `
    -ArgumentList "app.py", "--host", "127.0.0.1", "--port", "$Port" `
    -WorkingDirectory $ProjectRoot `
    -RedirectStandardOutput $LogFile `
    -RedirectStandardError $ErrFile `
    -WindowStyle Hidden `
    -PassThru

Set-Content -Path $PidFile -Value $proc.Id -Encoding ASCII

# 6. Aguarda o servidor ficar disponivel
$ready = $false
for ($i = 0; $i -lt 30; $i++) {
    Start-Sleep -Milliseconds 500
    try {
        $resp = Invoke-WebRequest -Uri "$Url/api/health" -UseBasicParsing -TimeoutSec 2
        if ($resp.StatusCode -eq 200) {
            $ready = $true
            break
        }
    } catch {
        if ($proc.HasExited) { break }
    }
}

if (-not $ready) {
    Write-Host "[PetQuest] Nao foi possivel confirmar a inicializacao do servidor." -ForegroundColor Red
    if (Test-Path $ErrFile) {
        Get-Content $ErrFile | Select-Object -Last 15
    }
    exit 1
}

Write-Host "[PetQuest] Aplicacao pronta em $Url (PID $($proc.Id))" -ForegroundColor Green
Write-Host "[PetQuest] Para encerrar, execute: .\stop.ps1" -ForegroundColor Yellow

# 7. Abre automaticamente no navegador padrao
if (-not $NoBrowser) {
    Start-Process $Url
}
