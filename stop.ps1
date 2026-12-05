<#
.SYNOPSIS
  Encerra o servidor local do PetQuest iniciado pelo start.ps1.
#>
$ErrorActionPreference = "SilentlyContinue"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$PidFile = Join-Path $ProjectRoot ".petquest.pid"
$stopped = $false

if (Test-Path $PidFile) {
    $savedPid = (Get-Content $PidFile | Select-Object -First 1)
    if ($savedPid) {
        $proc = Get-Process -Id ([int]$savedPid) -ErrorAction SilentlyContinue
        if ($proc) {
            Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
            Write-Host "[PetQuest] Servidor encerrado com sucesso (PID $($proc.Id))." -ForegroundColor Green
            $stopped = $true
        }
    }
    Remove-Item $PidFile -Force -ErrorAction SilentlyContinue
}

if (-not $stopped) {
    $fallback = Get-CimInstance Win32_Process | Where-Object {
        $_.CommandLine -and $_.CommandLine -match "app\.py" -and $_.CommandLine -match "127\.0\.0\.1"
    }
    foreach ($item in $fallback) {
        Stop-Process -Id $item.ProcessId -Force -ErrorAction SilentlyContinue
        Write-Host "[PetQuest] Processo do servidor encerrado (PID $($item.ProcessId))." -ForegroundColor Green
        $stopped = $true
    }
}

if (-not $stopped) {
    Write-Host "[PetQuest] Nenhum servidor em execucao foi encontrado." -ForegroundColor Yellow
}
