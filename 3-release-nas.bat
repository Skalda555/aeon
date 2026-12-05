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
function HashFile([string]$path) {
    $stream = [IO.File]::OpenRead($path)
    try { $h = [Security.Cryptography.SHA256]::Create(); try { return ([BitConverter]::ToString($h.ComputeHash($stream))).Replace('-', '').ToLowerInvariant() } finally { $h.Dispose() } } finally { $stream.Dispose() }
}
$partial = $null
try {
    $target = if ($env:AEON_TARGET) { $env:AEON_TARGET } else { 'Y:\aeon' }
    $images = Join-Path $env:LOCALAPPDATA 'AeonDeploy\images'
    $metaPath = if ($env:AEON_ARTIFACT) { $env:AEON_ARTIFACT } else {
        if (-not (Test-Path -LiteralPath $images -PathType Container)) { throw 'Nenalezen zadny build. Nejprve spustte 1-build.bat.' }
        $latest = Get-ChildItem -LiteralPath $images -Filter 'aeon-*.tar.json' -File | Sort-Object LastWriteTimeUtc -Descending | Select-Object -First 1
        if (-not $latest) { throw 'Nenalezen zadny dokonceny build. Nejprve spustte 1-build.bat.' }
        $latest.FullName
    }
    $metaPath = [IO.Path]::GetFullPath($metaPath.Trim('"'))
    if (-not $metaPath.EndsWith('.tar.json', [StringComparison]::OrdinalIgnoreCase)) { throw 'Vyberte metadata .tar.json z 1-build.' }
    $tar = $metaPath.Substring(0, $metaPath.Length - 5)
    $meta = Get-Content -LiteralPath $metaPath -Raw | ConvertFrom-Json
    if ($meta.version -ne 1 -or $meta.commit -notmatch '^[0-9a-f]{40}$' -or $meta.image -cne "aeon-dashboard:commit-$($meta.commit)" -or $meta.imageId -notmatch '^sha256:[0-9a-f]{64}$' -or $meta.platform -cne 'linux/amd64' -or $meta.sha256 -notmatch '^[0-9a-f]{64}$') { throw 'Neplatna metadata obrazu.' }
    if (-not (Test-Path -LiteralPath $tar -PathType Leaf) -or (HashFile $tar) -cne $meta.sha256) { throw 'Archiv chybi nebo nesouhlasi jeho SHA256.' }
    if (-not (Test-Path -LiteralPath (Join-Path $target 'docker-compose.yml') -PathType Leaf) -or -not (Test-Path -LiteralPath (Join-Path $target 'github-token') -PathType Leaf)) { throw 'Cil neni pripraveny projekt Aeon.' }
    $compose = [IO.File]::ReadAllText((Join-Path $target 'docker-compose.yml'))
    if ($compose -notmatch '(?m)^\s*image:\s*["'']?aeon-dashboard:synology["'']?\s*$' -or $compose -notmatch '(?m)^\s*dashboard_state:\s*$') { throw 'Neznama konfigurace Compose.' }
    $drive = [IO.DriveInfo]::new([IO.Path]::GetPathRoot([IO.Path]::GetFullPath($target)))
    if ($drive.AvailableFreeSpace -lt (Get-Item -LiteralPath $tar).Length) { throw 'Na cili neni dost volneho mista.' }
    $name = 'aeon-image-' + $meta.commit + '-' + [guid]::NewGuid().ToString('N') + '.tar'
    $destination = Join-Path $target $name
    $partial = "$destination.partial"
    Write-Host "Commit: $($meta.commit)"
    Write-Host "Cil: $destination"
    Write-Host 'Prenese se pouze archiv obrazu a metadata. Compose, token a data zustanou beze zmeny.'
    if ((Read-Host 'Prenest archiv? Napiste ANO') -cne 'ANO') { Write-Host 'Zruseno.'; exit 0 }
    $inputStream = [IO.File]::OpenRead($tar)
    try { $outputStream = [IO.File]::Open($partial, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::None); try { $inputStream.CopyTo($outputStream) } finally { $outputStream.Dispose() } } finally { $inputStream.Dispose() }
    if ((HashFile $partial) -cne $meta.sha256) { throw 'Kontrola preneseneho archivu selhala.' }
    [IO.File]::Move($partial, $destination)
    $partial = $null
    [IO.File]::Copy($metaPath, "$destination.json", $false)
    Write-Host "Preneseno a overeno: $destination"
    Write-Host 'V Container Manageru rucne importujte obraz a zachovejte predchozi obraz pro navrat.'
    Write-Host 'Compose pouziva aeon-dashboard:synology: novy obraz je nutne oznacit touto znackou a kontejner znovu vytvorit bez buildu.'
    Write-Host 'Samotny restart existujiciho kontejneru jeho obraz nezmeni. Neodstranujte Compose ani svazek.'
    exit 0
} catch { Write-Host "CHYBA: $($_.Exception.Message)" -ForegroundColor Red; exit 1 }
finally { if ($partial -and [IO.File]::Exists($partial)) { [IO.File]::Delete($partial) } }
