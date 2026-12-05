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
    $sshTarget = if ($env:AEON_SSH_TARGET) { $env:AEON_SSH_TARGET } else { Read-Host 'Uzivatelske jmeno na NAS (nebo uzivatel@adresa)' }
    $sshTarget = ([string]$sshTarget).Trim()
    if ($sshTarget -match '^[A-Za-z0-9_][A-Za-z0-9_.-]*$') { $sshTarget += '@192.168.3.40' }
    if ($sshTarget -notmatch '^[A-Za-z0-9_][A-Za-z0-9_.-]*@[A-Za-z0-9][A-Za-z0-9.-]*$') { throw 'Zadejte uzivatelske jmeno nebo uzivatel@adresa.' }
    $remoteDir = if ($env:AEON_NAS_DIR) { $env:AEON_NAS_DIR } else { '/volume1/docker/aeon' }
    if ($remoteDir -notmatch '^/[A-Za-z0-9_./-]+$' -or $remoteDir -match '(^|/)\.\.?(/|$)') { throw 'Neplatna cesta na NAS.' }
    $remoteDir = $remoteDir.TrimEnd('/')
    if (-not (Get-Command ssh.exe -ErrorAction SilentlyContinue)) { throw 'Chybi OpenSSH klient.' }
    $sshPort = 2222
    $sshHost = ($sshTarget -split '@', 2)[1]
    $client = [Net.Sockets.TcpClient]::new()
    try {
        $pending = $client.BeginConnect($sshHost, $sshPort, $null, $null)
        if (-not $pending.AsyncWaitHandle.WaitOne(5000)) { throw 'Vyprsel cas pripojeni.' }
        $client.EndConnect($pending)
    } catch { throw "SSH na ${sshHost}:$sshPort neni dostupne. Archiv nebyl prenesen." }
    finally { $client.Dispose() }
    $existing = Get-ChildItem -LiteralPath $target -Filter "aeon-image-$($meta.commit)-*.tar" -File | Where-Object {
        $_.Name -match '^aeon-image-[0-9a-f]{40}-[0-9a-f]{32}\.tar$' -and $_.Length -eq (Get-Item -LiteralPath $tar).Length -and (HashFile $_.FullName) -ceq $meta.sha256
    } | Select-Object -First 1
    $name = if ($existing) { $existing.Name } else { 'aeon-image-' + $meta.commit + '-' + [guid]::NewGuid().ToString('N') + '.tar' }
    $destination = Join-Path $target $name
    Write-Host "Commit: $($meta.commit)"
    Write-Host "Cil: $destination"
    Write-Host "SSH: ${sshTarget}:$sshPort, projekt aeon, adresar $remoteDir"
    Write-Host 'Obraz bude importovan a dashboard znovu vytvoren bez buildu. Compose, token a data zustanou zachovany.'
    if ((Read-Host 'Nasadit tento obraz? Napiste ANO') -cne 'ANO') { Write-Host 'Zruseno.'; exit 0 }
    if ($existing) {
        Write-Host "Pouzivam jiz preneseny a overeny archiv: $destination"
    } else {
        $drive = [IO.DriveInfo]::new([IO.Path]::GetPathRoot([IO.Path]::GetFullPath($target)))
        if ($drive.AvailableFreeSpace -lt (Get-Item -LiteralPath $tar).Length) { throw 'Na cili neni dost volneho mista.' }
        $partial = "$destination.partial"
        $inputStream = [IO.File]::OpenRead($tar)
        try { $outputStream = [IO.File]::Open($partial, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::None); try { $inputStream.CopyTo($outputStream) } finally { $outputStream.Dispose() } } finally { $inputStream.Dispose() }
        if ((HashFile $partial) -cne $meta.sha256) { throw 'Kontrola preneseneho archivu selhala.' }
        [IO.File]::Move($partial, $destination)
        $partial = $null
        [IO.File]::Copy($metaPath, "$destination.json", $false)
        Write-Host "Preneseno a overeno: $destination"
    }
    $composeHash = HashFile (Join-Path $target 'docker-compose.yml')
    $remoteScript = @'
set -eu
dir=$1
archive=$2
expected_hash=$3
commit=$4
compose_hash=$5
cd "$dir"
command -v docker >/dev/null
command -v sha256sum >/dev/null
docker compose version >/dev/null
[ "$(sha256sum docker-compose.yml | cut -d ' ' -f1)" = "$compose_hash" ] || { echo 'Compose na NAS neodpovida sdilene slozce.' >&2; exit 1; }
[ "$(sha256sum "$archive" | cut -d ' ' -f1)" = "$expected_hash" ] || { echo 'Nesouhlasi SHA256 archivu na NAS.' >&2; exit 1; }
ids=$(docker ps -q --filter label=com.docker.compose.project=aeon --filter label=com.docker.compose.service=dashboard)
set -- $ids
[ "$#" -eq 1 ] || { echo 'Neni nalezen prave jeden bezici dashboard projektu aeon.' >&2; exit 1; }
old_id=$(docker inspect --format '{{.Image}}' "$1")
working_dir=$(docker inspect --format '{{index .Config.Labels "com.docker.compose.project.working_dir"}}' "$1")
config_files=$(docker inspect --format '{{index .Config.Labels "com.docker.compose.project.config_files"}}' "$1")
[ "$working_dir" = "$dir" ] && [ "$config_files" = "$dir/docker-compose.yml" ] || { echo 'Bezi jiny Compose projekt nebo konfigurace.' >&2; exit 1; }
images=$(docker compose -p aeon -f "$dir/docker-compose.yml" config --images)
[ "$images" = 'aeon-dashboard:synology' ] || { echo 'Compose pouziva neocekavany obraz nebo dalsi sluzby.' >&2; exit 1; }
suffix=${archive##*-}
suffix=${suffix%.tar}
backup="aeon-dashboard:rollback-$(date +%Y%m%d%H%M%S)-$suffix"
docker image tag "$old_id" "$backup"
echo "Predchozi obraz: $backup ($old_id)"
docker load -i "$archive"
new="aeon-dashboard:commit-$commit"
[ "$(docker image inspect --format '{{index .Config.Labels "org.opencontainers.image.revision"}}' "$new")" = "$commit" ] || { echo 'Nesouhlasi commit obrazu.' >&2; exit 1; }
[ "$(docker image inspect --format '{{.Os}}/{{.Architecture}}' "$new")" = 'linux/amd64' ] || { echo 'Nesouhlasi platforma obrazu.' >&2; exit 1; }
rollback() {
  echo "Nasazeni selhalo; obnovuji $backup." >&2
  docker image tag "$old_id" aeon-dashboard:synology && docker compose -p aeon -f "$dir/docker-compose.yml" up -d --no-deps --no-build --force-recreate dashboard || echo "Automaticky navrat selhal; zachovan $backup." >&2
}
trap 'rollback' 0
docker image tag "$new" aeon-dashboard:synology
docker compose -p aeon -f "$dir/docker-compose.yml" up -d --no-deps --no-build --force-recreate dashboard
count=0
while [ "$count" -lt 36 ]; do
  id=$(docker compose -p aeon -f "$dir/docker-compose.yml" ps -q dashboard)
  state=$(docker inspect --format '{{.State.Status}} {{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}}' "$id")
  [ "$state" = 'running healthy' ] && break
  case "$state" in *unhealthy*|exited*|dead*) echo "Dashboard: $state" >&2; exit 1;; esac
  count=$((count+1))
  sleep 5
done
[ "$state" = 'running healthy' ] || { echo 'Dashboard nedosahl healthy.' >&2; exit 1; }
trap - 0
echo "Nasazeno a healthy. Predchozi obraz: $backup"
'@
    $encoded = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($remoteScript.Replace("`r", '')))
    $command = "printf %s $encoded | base64 -d | sh -s -- '$remoteDir' '$remoteDir/$name' '$($meta.sha256)' '$($meta.commit)' '$composeHash'"
    & ssh.exe -p $sshPort -o ConnectTimeout=10 -- $sshTarget $command
    if ($LASTEXITCODE -ne 0) { throw 'SSH nasazeni selhalo. Zkontrolujte vystup a stav NAS; archiv zustava na sdileni.' }
    exit 0
} catch { Write-Host "CHYBA: $($_.Exception.Message)" -ForegroundColor Red; exit 1 }
finally { if ($partial -and [IO.File]::Exists($partial)) { [IO.File]::Delete($partial) } }
