<#
.SYNOPSIS
  Encerra completamente o servidor local do PetQuest (incluindo processos filhos do ambiente virtual).
#>
param(
    [int]$Port = 5000
)

$ErrorActionPreference = "SilentlyContinue"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$PidFile = Join-Path $ProjectRoot ".petquest.pid"
$Url = "http://127.0.0.1:$Port"
$stopped = $false

function Stop-ProcessTree {
    param([int]$TargetPid)
    if ($TargetPid -le 0) { return $false }
    $exists = Get-Process -Id $TargetPid -ErrorAction SilentlyContinue
    if (-not $exists) { return $false }
    $null = & taskkill.exe /PID $TargetPid /T /F 2>$null
    return $true
}

# Camada 1: Encerramento gracioso via HTTP /api/shutdown
try {
    $health = Invoke-RestMethod -Uri "$Url/api/health" -TimeoutSec 1 -ErrorAction Stop
    if ($health.app -eq "PetQuest") {
        $null = Invoke-RestMethod -Uri "$Url/api/shutdown" -Method Post -TimeoutSec 2 -ErrorAction SilentlyContinue
        Start-Sleep -Milliseconds 600
        $stopped = $true
    }
} catch {
    # Servidor pode nao estar respondendo via HTTP; segue para encerramento por PID/porta
}

# Camada 2: Encerra a arvore do PID salvo em .petquest.pid (se ainda ativo)
if (Test-Path $PidFile) {
    $rawPid = (Get-Content $PidFile -ErrorAction SilentlyContinue | Select-Object -First 1)
    $parsedPid = 0
    if ($rawPid -and [int]::TryParse($rawPid.Trim(), [ref]$parsedPid)) {
        if (Stop-ProcessTree -TargetPid $parsedPid) {
            $stopped = $true
        }
    }
    Remove-Item $PidFile -Force -ErrorAction SilentlyContinue
}

# Camada 3: Varre qualquer processo filho restante ainda escutando na porta configurada
$listeners = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
foreach ($conn in $listeners) {
    $ownerPid = [int]$conn.OwningProcess
    if ($ownerPid -gt 0) {
        if (Stop-ProcessTree -TargetPid $ownerPid) {
            $stopped = $true
        }
    }
}

# Aguarda brevemente a liberacao da porta e confirma o estado
Start-Sleep -Milliseconds 300
$stillListening = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue

if ($stillListening) {
    Write-Host "[PetQuest] Aviso: ainda ha um processo ativo na porta $Port." -ForegroundColor Red
    exit 1
}

if ($stopped) {
    Write-Host "[PetQuest] Servidor encerrado com sucesso e porta $Port liberada." -ForegroundColor Green
} else {
    Write-Host "[PetQuest] Nenhum servidor PetQuest em execucao na porta $Port." -ForegroundColor Yellow
}
exit 0
