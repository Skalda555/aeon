@echo off
setlocal
set "AEON_SCRIPT=%~f0"
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -Command "$s=[IO.File]::ReadAllText($env:AEON_SCRIPT); $m='# === POWERSHELL ==='; & ([scriptblock]::Create($s.Substring($s.LastIndexOf($m)+$m.Length)))"
set "RC=%ERRORLEVEL%"
echo.
pause
exit /b %RC%
# === POWERSHELL ===
$ErrorActionPreference = 'Stop'
try {
    $target = if ($env:AEON_TARGET) { $env:AEON_TARGET } else { 'Y:\aeon' }
    if (-not (Test-Path -LiteralPath $target -PathType Container)) { throw "Slozka NAS neni dostupna: $target" }
    if (-not (Test-Path -LiteralPath (Join-Path $target 'docker-compose.yml') -PathType Leaf)) { throw 'Chybi docker-compose.yml.' }
    if (-not (Test-Path -LiteralPath (Join-Path $target 'github-token') -PathType Leaf)) { throw 'Chybi soubor github-token.' }
    $compose = [IO.File]::ReadAllText((Join-Path $target 'docker-compose.yml'))
    if ($compose -notmatch '(?m)^\s*image:\s*["'']?aeon-dashboard:synology["'']?\s*$' -or $compose -notmatch '(?m)^\s*dashboard_state:\s*$') { throw 'Neznama konfigurace Compose; zkontrolujte ji pred prenosem.' }
    $drive = [IO.DriveInfo]::new([IO.Path]::GetPathRoot([IO.Path]::GetFullPath($target)))
    Write-Host "NAS slozka: $target"
    Write-Host ('Volne misto: {0:N1} GB' -f ($drive.AvailableFreeSpace / 1GB))
    Write-Host 'Compose a soubor tokenu existuji; obsah tokenu nebyl cten.'
    Write-Host 'Kontrola je pouze pro cteni. Stav kontejneru a moznost importu obrazu nelze pres sdilenou slozku overit.'
    exit 0
} catch { Write-Host "CHYBA: $($_.Exception.Message)" -ForegroundColor Red; exit 1 }
