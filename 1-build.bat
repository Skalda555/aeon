@echo off
setlocal
set "AEON_BUILD_SCRIPT=%~f0"
set "AEON_BUILD_ROOT=%~dp0"
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -Command "$s=[IO.File]::ReadAllText($env:AEON_BUILD_SCRIPT); $m='# === POWERSHELL ==='; & ([scriptblock]::Create($s.Substring($s.LastIndexOf($m)+$m.Length)))"
set "RC=%ERRORLEVEL%"
echo.
pause
exit /b %RC%
# === POWERSHELL ===
$ErrorActionPreference = 'Stop'
$root = $env:AEON_BUILD_ROOT
$stage = Join-Path ([IO.Path]::GetTempPath()) ('aeon-build-' + [guid]::NewGuid().ToString('N'))
function Git([string[]]$argsList) {
    $result = & git.exe -C $root @argsList
    if ($LASTEXITCODE -ne 0) { throw "Git selhal: $($argsList[0])" }
    return $result
}
try {
    $origin = [string](Git @('remote','get-url','origin'))
    if ($origin -notmatch '^(https://github\.com/|git@github\.com:|ssh://git@github\.com/)Skalda555/aeon(?:\.git)?/?$') { throw 'Neocekavany origin.' }
    Git @('fetch','--no-tags','origin','refs/heads/main:refs/remotes/origin/main') | Out-Null
    $sha = [string](Git @('rev-parse','refs/remotes/origin/main'))
    if ($sha -notmatch '^[0-9a-f]{40}$') { throw 'Neplatny commit.' }
    Write-Host "Aktualni origin/main: $sha"
    Write-Host 'Build pouzije pouze obsah tohoto commitu, nikoli rozpracovane soubory.'
    if ((Read-Host 'Sestavit zobrazeny commit? Napiste ANO') -cne 'ANO') { Write-Host 'Build zrusen.'; exit 0 }
    [void][IO.Directory]::CreateDirectory($stage)
    $archive = Join-Path $stage 'source.zip'
    Git @('archive','--format=zip',"--output=$archive",$sha) | Out-Null
    $snapshot = Join-Path $stage 'source'
    Expand-Archive -LiteralPath $archive -DestinationPath $snapshot
    $tag = "aeon-dashboard:commit-$sha"
    & docker.exe build --platform linux/amd64 --label "org.opencontainers.image.revision=$sha" --tag $tag $snapshot
    if ($LASTEXITCODE -ne 0) { throw 'Docker build selhal.' }
    $platform = & docker.exe image inspect --format '{{.Os}}/{{.Architecture}}' $tag
    if ($LASTEXITCODE -ne 0 -or $platform -ne 'linux/amd64') { throw 'Obraz nema platformu linux/amd64.' }
    $id = & docker.exe image inspect --format '{{.Id}}' $tag
    if ($LASTEXITCODE -ne 0 -or $id -notmatch '^sha256:[0-9a-f]{64}$') { throw 'Nelze overit ID obrazu.' }
    $out = Join-Path $env:LOCALAPPDATA 'AeonDeploy\images'
    [void][IO.Directory]::CreateDirectory($out)
    $tar = Join-Path $out ("aeon-$sha-" + [guid]::NewGuid().ToString('N') + '.tar')
    & docker.exe save --output $tar $tag
    if ($LASTEXITCODE -ne 0) { throw 'Docker save selhal; archiv nepouzivejte.' }
    $stream = [IO.File]::OpenRead($tar)
    try { $hasher = [Security.Cryptography.SHA256]::Create(); try { $hash = ([BitConverter]::ToString($hasher.ComputeHash($stream))).Replace('-', '').ToLowerInvariant() } finally { $hasher.Dispose() } } finally { $stream.Dispose() }
    @{version=1; commit=$sha; image=$tag; imageId=$id; platform=$platform; sha256=$hash} | ConvertTo-Json | Set-Content -LiteralPath "$tar.json" -Encoding UTF8
    Write-Host "Obraz: $tar"
    Write-Host "ID: $id"
    Write-Host "SHA256: $hash"
    exit 0
} catch { Write-Host "CHYBA: $($_.Exception.Message)" -ForegroundColor Red; exit 1 }
finally { if (Test-Path -LiteralPath $stage) { Remove-Item -LiteralPath $stage -Recurse -Force -ErrorAction SilentlyContinue } }
