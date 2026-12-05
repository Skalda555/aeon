@echo off
setlocal
set "AEON_SCRIPT=%~f0"
set "AEON_ROOT=%~dp0"
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -Command "$s=[IO.File]::ReadAllText($env:AEON_SCRIPT); $m='# === POWERSHELL ==='; & ([scriptblock]::Create($s.Substring($s.LastIndexOf($m)+$m.Length)))"
set "RC=%ERRORLEVEL%"
echo.
if not "%AEON_NO_PAUSE%"=="1" pause
exit /b %RC%
# === POWERSHELL ===
$ErrorActionPreference = 'Stop'
$root = $env:AEON_ROOT.TrimEnd('\')
$partial = $null

function Get-Sha256([string]$Path) {
    $stream = [IO.File]::OpenRead($Path)
    try {
        $hasher = [Security.Cryptography.SHA256]::Create()
        try {
            return ([BitConverter]::ToString($hasher.ComputeHash($stream))).Replace('-', '').ToLowerInvariant()
        } finally { $hasher.Dispose() }
    } finally { $stream.Dispose() }
}

try {
    $target = if ($env:AEON_TARGET) { $env:AEON_TARGET } else { 'Y:\aeon' }
    $localDir = Join-Path $env:LOCALAPPDATA 'AeonDeploy'
    $metaPath = Join-Path $localDir 'aeon-dashboard-latest.json'
    $tarPath = Join-Path $localDir 'aeon-dashboard-latest.tar'

    Write-Host '=== 3) RELEASE NAS (prenos na Y:\aeon bez buildu na NAS) ===' -ForegroundColor Cyan

    if (-not (Test-Path -LiteralPath $metaPath -PathType Leaf) -or -not (Test-Path -LiteralPath $tarPath -PathType Leaf)) {
        throw 'Nenalezen lokalni build. Nejprve spustte 1-build.bat.'
    }

    $meta = Get-Content -LiteralPath $metaPath -Raw | ConvertFrom-Json
    if ($meta.version -ne 1 -or $meta.commit -notmatch '^[0-9a-f]{40}$' -or $meta.image -cne 'aeon-dashboard:synology' -or $meta.platform -cne 'linux/amd64' -or $meta.sha256 -notmatch '^[0-9a-f]{64}$') {
        throw 'Neplatna metadata lokalniho buildu. Spustte znovu 1-build.bat.'
    }

    Write-Host 'Overuji integritu lokalniho archivu...'
    if ((Get-Sha256 $tarPath) -cne $meta.sha256) {
        throw 'Lokalni archiv je poskozeny (nesouhlasi SHA256). Spustte znovu 1-build.bat.'
    }

    if (-not (Test-Path -LiteralPath $target -PathType Container)) { throw "Slozka NAS neni dostupna: $target" }
    $composePath = Join-Path $target 'docker-compose.yml'
    $tokenPath = Join-Path $target 'github-token'
    if (-not (Test-Path -LiteralPath $composePath -PathType Leaf) -or -not (Test-Path -LiteralPath $tokenPath -PathType Leaf)) {
        throw "Cil $target neni pripraveny projekt Aeon (chybi docker-compose.yml nebo github-token)."
    }
    $compose = [IO.File]::ReadAllText($composePath)
    if ($compose -notmatch '(?m)^\s*image:\s*["'']?aeon-dashboard:synology["'']?\s*$' -or $compose -notmatch '(?m)^\s*dashboard_state:\s*$') {
        throw 'Neznama konfigurace docker-compose.yml na NAS.'
    }

    $tarSize = (Get-Item -LiteralPath $tarPath).Length
    $destination = Join-Path $target 'aeon-dashboard-latest.tar'
    $nasMetaPath = Join-Path $target '.aeon-release.json'

    $alreadySame = $false
    if ((Test-Path -LiteralPath $destination -PathType Leaf) -and ((Get-Item -LiteralPath $destination).Length -eq $tarSize)) {
        if ((Get-Sha256 $destination) -ceq $meta.sha256) { $alreadySame = $true }
    }

    Write-Host ''
    Write-Host "Commit:   $($meta.commit)"
    Write-Host "Zprava:   $($meta.subject)"
    Write-Host "Build:    $($meta.builtAt)"
    Write-Host "Velikost: $([Math]::Round($tarSize / 1MB, 1)) MB"
    Write-Host "Cil:      $destination"
    Write-Host 'Zachovano beze zmeny: docker-compose.yml, github-token a Docker volume dashboard_state.' -ForegroundColor Yellow
    Write-Host ''

    if ($alreadySame) {
        Write-Host 'Stejny archiv uz je na NAS overeny.' -ForegroundColor Green
    }

    if ((Read-Host 'Pokracovat s prenosem na NAS? Napiste ANO') -cne 'ANO') {
        Write-Host 'Zruseno, nic se nezmenilo.' -ForegroundColor Yellow
        exit 0
    }

    if (-not $alreadySame) {
        $drive = [IO.DriveInfo]::new([IO.Path]::GetPathRoot([IO.Path]::GetFullPath($target)))
        if ($drive.AvailableFreeSpace -lt ($tarSize + 100MB)) {
            throw 'Na NAS neni dostatek volneho mista pro prenos archivu.'
        }

        $partial = "$destination.partial"
        if (Test-Path -LiteralPath $partial) { Remove-Item -LiteralPath $partial -Force }

        Write-Host "Kopiruji archiv na $target ..." -ForegroundColor Cyan
        $inStream = [IO.File]::OpenRead($tarPath)
        try {
            $outStream = [IO.File]::Open($partial, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::None)
            try { $inStream.CopyTo($outStream) } finally { $outStream.Dispose() }
        } finally { $inStream.Dispose() }

        Write-Host 'Overuji SHA256 preneseneho archivu na NAS...'
        if ((Get-Sha256 $partial) -cne $meta.sha256) {
            throw 'Kontrola SHA256 preneseneho archivu na NAS selhala.'
        }

        Move-Item -LiteralPath $partial -Destination $destination -Force
        $partial = $null
        Write-Host "Preneseno a overeno: $destination" -ForegroundColor Green
    }

    $releaseMeta = [ordered]@{
        version       = 1
        source        = $meta.source
        commit        = $meta.commit
        subject       = $meta.subject
        image         = $meta.image
        imageId       = $meta.imageId
        platform      = $meta.platform
        sizeBytes     = $meta.sizeBytes
        sha256        = $meta.sha256
        builtAt       = $meta.builtAt
        transferredAt = (Get-Date).ToUniversalTime().ToString('o')
    }
    $releaseMeta | ConvertTo-Json | Set-Content -LiteralPath $nasMetaPath -Encoding UTF8

    Write-Host ''
    Write-Host '=== DOKONCENI V SYNOLOGY DSM (bez buildu) ===' -ForegroundColor Green
    Write-Host '1. Import noveho obrazu:'
    Write-Host '   Container Manager -> Image -> Manage -> Import -> Add from file'
    Write-Host '   Vyberte: /docker/aeon/aeon-dashboard-latest.tar'
    Write-Host '   (aktualizuje tag aeon-dashboard:synology)'
    Write-Host '2. Aktivace noveho obrazu (pouhe Stop + Start novy obraz NEAKTIVUJE!):'
    Write-Host '   Container Manager -> Container -> vyberte kontejner dashboardu:'
    Write-Host '   Action -> Stop -> Action -> Reset -> Action -> Start'
    Write-Host '   (Reset znovu vytvori kontejner z noveho obrazu; nastaveni, github-token a svazek dashboard_state zustanou zachovany.)'
    Write-Host '   Pokud je Reset v DSM u kontejneru projektu nedostupny, spustte na NAS (napr. Planovac uloh / terminal):'
    Write-Host '   docker compose -p aeon -f /volume1/docker/aeon/docker-compose.yml up -d --no-build --force-recreate dashboard'
    Write-Host '3. Pockejte na stav healthy.'
    Write-Host '   (NEPOUZIVEJTE Project -> Build, Clean ani Delete!)'
    Write-Host ''
    Read-Host 'Po importu obrazu a znovu vytvoreni kontejneru v DSM stisknete Enter pro overeni'

    $checkScript = Join-Path $root '2-check-nas.bat'
    if (Test-Path -LiteralPath $checkScript -PathType Leaf) {
        $prevNoPause = $env:AEON_NO_PAUSE
        $env:AEON_NO_PAUSE = '1'
        try { & cmd.exe /c "`"$checkScript`"" } finally { $env:AEON_NO_PAUSE = $prevNoPause }
    }
    exit 0
} catch {
    Write-Host "CHYBA: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
} finally {
    if ($partial -and (Test-Path -LiteralPath $partial)) { Remove-Item -LiteralPath $partial -Force -ErrorAction SilentlyContinue }
}
