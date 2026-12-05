@echo off
setlocal
set "AEON_SCRIPT=%~f0"
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -Command "$s=[IO.File]::ReadAllText($env:AEON_SCRIPT); $m='# === POWERSHELL ==='; & ([scriptblock]::Create($s.Substring($s.LastIndexOf($m)+$m.Length)))"
set "RC=%ERRORLEVEL%"
echo.
if not "%AEON_NO_PAUSE%"=="1" pause
exit /b %RC%
# === POWERSHELL ===
$ErrorActionPreference = 'Stop'

try {
    $target = if ($env:AEON_TARGET) { $env:AEON_TARGET } else { 'Y:\aeon' }
    $healthUrl = if ($env:AEON_HEALTH_URL) { $env:AEON_HEALTH_URL } else { 'http://192.168.3.40:1111/' }
    $localDir = Join-Path $env:LOCALAPPDATA 'AeonDeploy'
    $localMetaPath = Join-Path $localDir 'aeon-dashboard-latest.json'
    $localTarPath = Join-Path $localDir 'aeon-dashboard-latest.tar'

    Write-Host '=== 2) CHECK NAS (jen pro cteni, nic nemeni) ===' -ForegroundColor Cyan

    Write-Host ''
    Write-Host '== 1) Pripravenost slozky NAS ==' -ForegroundColor Cyan
    if (-not (Test-Path -LiteralPath $target -PathType Container)) { throw "Slozka NAS neni dostupna: $target" }
    $composePath = Join-Path $target 'docker-compose.yml'
    $tokenPath = Join-Path $target 'github-token'
    if (-not (Test-Path -LiteralPath $composePath -PathType Leaf)) { throw "Chybi $composePath" }
    if (-not (Test-Path -LiteralPath $tokenPath -PathType Leaf)) { throw "Chybi $tokenPath" }

    $compose = [IO.File]::ReadAllText($composePath)
    if ($compose -notmatch '(?m)^\s*image:\s*["'']?aeon-dashboard:synology["'']?\s*$' -or $compose -notmatch '(?m)^\s*dashboard_state:\s*$') {
        throw 'Neznama konfigurace docker-compose.yml na NAS (ocekava se image aeon-dashboard:synology a volume dashboard_state).'
    }

    $driveRoot = [IO.Path]::GetPathRoot([IO.Path]::GetFullPath($target))
    $drive = [IO.DriveInfo]::new($driveRoot)
    $freeGb = $drive.AvailableFreeSpace / 1GB

    Write-Host "NAS slozka:   $target (OK)" -ForegroundColor Green
    Write-Host 'Compose:      docker-compose.yml (OK: aeon-dashboard:synology + dashboard_state)' -ForegroundColor Green
    Write-Host 'Token:        github-token existuje (obsah nebyl cten)' -ForegroundColor Green
    $freeColor = if ($freeGb -lt 2) { 'Yellow' } else { 'Green' }
    Write-Host ('Volne misto:  {0:N1} GB' -f $freeGb) -ForegroundColor $freeColor

    Write-Host ''
    Write-Host '== 2) Porovnani buildu (PC vs. NAS) ==' -ForegroundColor Cyan
    $localMeta = $null
    if ((Test-Path -LiteralPath $localMetaPath -PathType Leaf) -and (Test-Path -LiteralPath $localTarPath -PathType Leaf)) {
        $localMeta = Get-Content -LiteralPath $localMetaPath -Raw | ConvertFrom-Json
        Write-Host "PC build:     $($localMeta.commit.Substring(0,8)) | $($localMeta.builtAt) | $([Math]::Round($localMeta.sizeBytes / 1MB, 1)) MB"
    } else {
        Write-Host 'PC build:     nenalezen (spustte 1-build.bat)' -ForegroundColor Yellow
    }

    $nasMetaPath = Join-Path $target '.aeon-release.json'
    $nasTarPath = Join-Path $target 'aeon-dashboard-latest.tar'
    $nasMeta = $null
    if (Test-Path -LiteralPath $nasMetaPath -PathType Leaf) {
        $nasMeta = Get-Content -LiteralPath $nasMetaPath -Raw | ConvertFrom-Json
        $tarInfo = if (Test-Path -LiteralPath $nasTarPath -PathType Leaf) { 'tar existuje' } else { 'tar chybi' }
        Write-Host "NAS release:  $($nasMeta.commit.Substring(0,8)) | preneseno $($nasMeta.transferredAt) ($tarInfo)"
    } else {
        Write-Host 'NAS release:  zatim bez zaznamu .aeon-release.json' -ForegroundColor Yellow
    }

    if ($localMeta -and $nasMeta) {
        if ($localMeta.sha256 -ceq $nasMeta.sha256) {
            Write-Host 'Stav archivu: SHODNE (na NAS je prenesen aktualni build z PC).' -ForegroundColor Green
        } else {
            Write-Host 'Stav archivu: PRIPRAVEN NOVY BUILD k prenosu (spustte 3-release-nas.bat).' -ForegroundColor Yellow
        }
    }

    Write-Host ''
    Write-Host "== 3) Dostupnost dashboardu ($healthUrl) ==" -ForegroundColor Cyan
    try {
        $resp = Invoke-WebRequest -UseBasicParsing -TimeoutSec 10 -Uri $healthUrl
        Write-Host "HTTP $($resp.StatusCode) - dashboard odpovida." -ForegroundColor Green
    } catch {
        Write-Host "Dashboard neodpovida: $($_.Exception.Message)" -ForegroundColor Yellow
    }

    Write-Host ''
    Write-Host 'Poznamka: HTTP kontrola overuje dostupnost webu. Po prenosu noveho archivu je nutne obraz v DSM importovat a restartovat projekt aeon.'
    exit 0
} catch {
    Write-Host "CHYBA: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}
