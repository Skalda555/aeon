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
$stage = Join-Path ([IO.Path]::GetTempPath()) ('aeon-build-' + [guid]::NewGuid().ToString('N'))
$tarPartial = $null

function Invoke-Git([string[]]$GitArgs) {
    $result = & git.exe -C $root @GitArgs
    if ($LASTEXITCODE -ne 0) { throw "Git selhal: $($GitArgs -join ' ')" }
    return $result
}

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
    Write-Host '=== 1) AEON BUILD (na PC z origin/main) ===' -ForegroundColor Cyan

    if (-not (Get-Command git.exe -ErrorAction SilentlyContinue)) { throw 'Chybi git.exe v PATH.' }
    if (-not (Get-Command docker.exe -ErrorAction SilentlyContinue)) { throw 'Chybi docker.exe v PATH.' }
    & docker.exe info 1>$null 2>$null
    if ($LASTEXITCODE -ne 0) { throw 'Docker Desktop nebezi. Spustte Docker a zkuste znovu.' }

    $origin = [string](Invoke-Git @('remote', 'get-url', 'origin'))
    if ($origin -notmatch '^(https://github\.com/|git@github\.com:|ssh://git@github\.com/)Skalda555/aeon(?:\.git)?/?$') {
        throw "Neocekavany git origin: $origin"
    }

    Write-Host 'Nacitam aktualni origin/main...'
    Invoke-Git @('fetch', '--no-tags', 'origin', 'refs/heads/main:refs/remotes/origin/main') | Out-Null
    $sha = [string](Invoke-Git @('rev-parse', 'refs/remotes/origin/main'))
    if ($sha -notmatch '^[0-9a-f]{40}$') { throw 'Neplatny commit SHA.' }
    $subject = [string](Invoke-Git @('show', '-s', '--format=%s', $sha))

    Write-Host "Commit:  $sha"
    Write-Host "Zprava:  $subject"
    Write-Host 'Build pouzije cisty obsah origin/main (lokalni rozpracovane soubory se nezarazuji).'
    Write-Host ''
    if ((Read-Host 'Sestavit tento commit? Napiste ANO') -cne 'ANO') {
        Write-Host 'Build zrusen.' -ForegroundColor Yellow
        exit 0
    }

    [void][IO.Directory]::CreateDirectory($stage)
    $archive = Join-Path $stage 'source.zip'
    $snapshot = Join-Path $stage 'source'
    Invoke-Git @('archive', '--format=zip', "--output=$archive", $sha) | Out-Null
    Expand-Archive -LiteralPath $archive -DestinationPath $snapshot

    $imageMain = 'aeon-dashboard:synology'
    $imageCommit = "aeon-dashboard:commit-$sha"

    Write-Host ''
    Write-Host "Spoustim docker build ($imageMain, linux/amd64)..." -ForegroundColor Cyan
    & docker.exe build --platform linux/amd64 --label "org.opencontainers.image.revision=$sha" --tag $imageMain --tag $imageCommit $snapshot
    if ($LASTEXITCODE -ne 0) { throw 'Docker build selhal.' }

    $platform = [string](& docker.exe image inspect --format '{{.Os}}/{{.Architecture}}' $imageMain)
    if ($LASTEXITCODE -ne 0 -or $platform -ne 'linux/amd64') { throw "Obraz nema platformu linux/amd64 ($platform)." }
    $imageId = [string](& docker.exe image inspect --format '{{.Id}}' $imageMain)
    if ($LASTEXITCODE -ne 0 -or $imageId -notmatch '^sha256:[0-9a-f]{64}$') { throw 'Nelze overit ID obrazu.' }

    $outDir = Join-Path $env:LOCALAPPDATA 'AeonDeploy'
    [void][IO.Directory]::CreateDirectory($outDir)
    $tarPath = Join-Path $outDir 'aeon-dashboard-latest.tar'
    $metaPath = Join-Path $outDir 'aeon-dashboard-latest.json'
    $tarPartial = "$tarPath.partial"
    if (Test-Path -LiteralPath $tarPartial) { Remove-Item -LiteralPath $tarPartial -Force }

    Write-Host ''
    Write-Host "Ukladam obraz do $tarPath ..." -ForegroundColor Cyan
    & docker.exe save --output $tarPartial $imageMain
    if ($LASTEXITCODE -ne 0) { throw 'Docker save selhal.' }

    $hash = Get-Sha256 $tarPartial
    $sizeBytes = (Get-Item -LiteralPath $tarPartial).Length
    Move-Item -LiteralPath $tarPartial -Destination $tarPath -Force
    $tarPartial = $null

    $meta = [ordered]@{
        version   = 1
        source    = 'origin/main'
        commit    = $sha
        subject   = $subject
        image     = $imageMain
        imageId   = $imageId
        platform  = $platform
        sizeBytes = $sizeBytes
        sha256    = $hash
        builtAt   = (Get-Date).ToUniversalTime().ToString('o')
    }
    $meta | ConvertTo-Json | Set-Content -LiteralPath $metaPath -Encoding UTF8

    Write-Host ''
    Write-Host 'HOTOVO: obraz je sestaveny a ulozeny na PC.' -ForegroundColor Green
    Write-Host "Archiv:  $tarPath ($([Math]::Round($sizeBytes / 1MB, 1)) MB)"
    Write-Host "Obraz:   $imageMain ($imageId)"
    Write-Host "SHA256:  $hash"
    Write-Host 'Dalsi krok: 2-check-nas.bat (kontrola NAS) a potom 3-release-nas.bat.'
    exit 0
} catch {
    Write-Host "CHYBA: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
} finally {
    if ($tarPartial -and (Test-Path -LiteralPath $tarPartial)) { Remove-Item -LiteralPath $tarPartial -Force -ErrorAction SilentlyContinue }
    if (Test-Path -LiteralPath $stage) { Remove-Item -LiteralPath $stage -Recurse -Force -ErrorAction SilentlyContinue }
}
