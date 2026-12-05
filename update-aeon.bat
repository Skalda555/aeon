@echo off
setlocal
set "AEON_UPDATE_SELF=%~f0"
set "AEON_UPDATE_SOURCE=%~dp0"
set "AEON_UPDATE_TARGET=Y:\aeon"
powershell.exe -NoLogo -NoProfile -Command "$s = [IO.File]::ReadAllText($env:AEON_UPDATE_SELF); $m = '# === POWERSHELL ==='; & ([scriptblock]::Create($s.Substring($s.LastIndexOf($m) + $m.Length)))"
set "RC=%ERRORLEVEL%"
echo.
if not "%RC%"=="0" echo Aktualizace nebyla dokoncena. Docker zatim nesestavujte.
pause
exit /b %RC%
# === POWERSHELL ===
$ErrorActionPreference = 'Stop'
$source = [IO.Path]::GetFullPath($env:AEON_UPDATE_SOURCE).TrimEnd('\')
$target = $env:AEON_UPDATE_TARGET
$manifest = Join-Path $target '.aeon-deployed.json'
$scope = @('Dockerfile', '.dockerignore', 'apps/dashboard', 'harness-adapter/harnesses.json', 'harness-adapter/gateways.json', 'scripts/validate-config.js', 'deploy/synology/start-dashboard.sh')
$required = @('Dockerfile', '.dockerignore', 'apps/dashboard/package.json', 'apps/dashboard/package-lock.json', 'harness-adapter/harnesses.json', 'harness-adapter/gateways.json', 'scripts/validate-config.js', 'deploy/synology/start-dashboard.sh')
$stage = Join-Path ([IO.Path]::GetTempPath()) ('aeon-update-' + [guid]::NewGuid().ToString('N'))
$backup = $null
$applied = @()
$manifestChanged = $false
function Invoke-AeonGit([string[]]$a) {
    $result = & git.exe -C $source @a
    if ($LASTEXITCODE -ne 0) { throw ('Git selhal: ' + ($a[0])) }
    return $result
}
function Allowed([string]$p) {
    if ([string]::IsNullOrWhiteSpace($p) -or $p -match '(^/|\\|:|(^|/)\.\.?(/|$))') { return $false }
    if ($p -match '(^|/)(\.env[^/]*|\.git|\.next|node_modules|outputs|secrets|github-token[^/]*|docker-compose[^/]*|compose\.ya?ml)(/|$)') { return $false }
    return (($scope -contains $p) -or $p.StartsWith('apps/dashboard/', [StringComparison]::Ordinal)) -and $p -ne 'apps/dashboard'
}
function PathAt([string]$root, [string]$relative) {
    if (-not (Allowed $relative)) { throw "Nepovolena cesta: $relative" }
    $p = Join-Path $root ($relative.Replace('/', '\'))
    $rootFull = [IO.Path]::GetFullPath($root).TrimEnd('\') + '\'
    $full = [IO.Path]::GetFullPath($p)
    if (-not $full.StartsWith($rootFull, [StringComparison]::OrdinalIgnoreCase)) { throw "Cesta mimo projekt: $relative" }
    return $full
}
function SafeTarget([string]$relative) {
    $p = PathAt $target $relative
    $cursor = $p
    while ($cursor -and $cursor -ne $target.TrimEnd('\')) {
        if (Test-Path -LiteralPath $cursor) {
            $item = Get-Item -LiteralPath $cursor -Force
            if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "Odkaz/junction v cilove ceste: $cursor" }
        }
        $cursor = Split-Path -Parent $cursor
    }
    return $p
}
function CopyFile([string]$from, [string]$to) {
    [void][IO.Directory]::CreateDirectory((Split-Path -Parent $to))
    [IO.File]::Copy($from, $to, $true)
    if ((Get-FileHash -LiteralPath $from -Algorithm SHA256).Hash -ne (Get-FileHash -LiteralPath $to -Algorithm SHA256).Hash) { throw "Kontrola kopie selhala: $to" }
}
try {
    Write-Host '=== Aktualizace Aeon dashboardu na NAS ===' -ForegroundColor Cyan
    Write-Host "Zdroj: $source"
    Write-Host "Cil:   $target"
    if (-not (Get-Command git.exe -ErrorAction SilentlyContinue)) { throw 'Git pro Windows nebyl nalezen.' }
    $top = [string](Invoke-AeonGit @('rev-parse','--show-toplevel'))
    if ([IO.Path]::GetFullPath($top).TrimEnd('\','/') -ne [IO.Path]::GetFullPath($source).TrimEnd('\','/')) { throw 'BAT musi byt v koreni lokalniho repozitare Aeon.' }
    $origin = [string](Invoke-AeonGit @('remote','get-url','origin'))
    if ($origin -notmatch '^(https://github\.com/|git@github\.com:|ssh://git@github\.com/)Skalda555/aeon(?:\.git)?/?$') { throw 'Origin neni ocekavany repozitar Skalda555/aeon.' }
    foreach ($f in @('Dockerfile','docker-compose.yml','apps/dashboard/package.json')) {
        if (-not (Test-Path -LiteralPath (Join-Path $target $f) -PathType Leaf)) { throw "Cilovy projekt neni kompletni: $f" }
    }
    if ((Get-Item -LiteralPath $target -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Cil je odkaz/junction.' }
    if (Test-Path -LiteralPath $manifest) {
        if ((Get-Item -LiteralPath $manifest -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Manifest je odkaz.' }
    }
    Write-Host 'Nacitam aktualni origin/main (bez zmen lokalni pracovni vetve)...'
    Invoke-AeonGit @('fetch','--no-tags','origin','refs/heads/main:refs/remotes/origin/main') | Out-Null
    $sha = [string](Invoke-AeonGit @('rev-parse','refs/remotes/origin/main'))
    if ($sha -notmatch '^[0-9a-f]{40,64}$') { throw 'Neplatny commit.' }
    Write-Host "Commit: $sha"
    [void][IO.Directory]::CreateDirectory($stage)
    $zip = Join-Path $stage 'source.zip'
    $snapshot = Join-Path $stage 'source'
    Invoke-AeonGit (@('archive','--format=zip',"--output=$zip",$sha,'--') + $scope) | Out-Null
    Expand-Archive -LiteralPath $zip -DestinationPath $snapshot
    $files = @((Get-ChildItem -LiteralPath $snapshot -File -Recurse -Force | ForEach-Object { $_.FullName.Substring($snapshot.Length + 1).Replace('\','/') }) | Where-Object { Allowed $_ } | Sort-Object -Unique)
    foreach ($f in $required) { if ($files -notcontains $f) { throw "V nove verzi chybi $f. Je nutne zkontrolovat rozsah aktualizace." } }
    $oldFiles = @()
    if (Test-Path -LiteralPath $manifest -PathType Leaf) {
        $old = Get-Content -LiteralPath $manifest -Raw | ConvertFrom-Json
        if ($old.version -ne 1 -or $old.repo -ne 'Skalda555/aeon' -or -not $old.files) { throw 'Neplatny manifest predchozi aktualizace.' }
        $oldFiles = @($old.files)
        foreach ($f in $oldFiles) { if (-not (Allowed $f)) { throw 'Manifest obsahuje nepovolenou cestu.' } }
    } else {
        Write-Host 'Prvni aktualizace: nezname stare soubory nebudou mazany.' -ForegroundColor Yellow
    }
    $changes = @()
    foreach ($f in $files) {
        $dst = SafeTarget $f
        $src = PathAt $snapshot $f
        $exists = Test-Path -LiteralPath $dst -PathType Leaf
        if ((Test-Path -LiteralPath $dst) -and -not $exists) { throw "Kolize souboru a slozky: $f" }
        if (-not $exists -or (Get-FileHash -LiteralPath $src -Algorithm SHA256).Hash -ne (Get-FileHash -LiteralPath $dst -Algorithm SHA256).Hash) {
            $changes += [pscustomobject]@{ path=$f; action='copy'; existed=[bool]$exists }
        }
    }
    foreach ($f in $oldFiles) {
        if ($files -notcontains $f) {
            $dst = SafeTarget $f
            if (Test-Path -LiteralPath $dst -PathType Leaf) { $changes += [pscustomobject]@{ path=$f; action='delete'; existed=$true } }
        }
    }
    Write-Host "Zmenene/nove soubory: $(@($changes | Where-Object action -eq 'copy').Count)"
    Write-Host "Odstranene soubory z minuleho manifestu: $(@($changes | Where-Object action -eq 'delete').Count)"
    foreach ($c in $changes) { Write-Host "  $($c.action) $($c.path)" }
    if (@($changes | Where-Object { $_.path -in @('Dockerfile','.dockerignore') }).Count -gt 0) {
        Write-Host 'POZOR: zmena Dockerfile/.dockerignore. Overte, ze aktualni build nepotrebuje dalsi cesty nebo upravu Compose.' -ForegroundColor Yellow
    }
    Write-Host 'Compose, github-token, .env, konfigurace, vystupy a Docker volume se nekopiruji.'
    if ((Read-Host 'Pokracovat? Napiste ANO') -ne 'ANO') { Write-Host 'Zruseno bez zmen na NAS.'; exit 0 }
    $backup = Join-Path (Join-Path $env:LOCALAPPDATA 'AeonDeploy\backups') ((Get-Date -Format 'yyyyMMdd-HHmmss') + '-' + $sha.Substring(0,8) + '-' + [guid]::NewGuid().ToString('N').Substring(0,6))
    [void][IO.Directory]::CreateDirectory($backup)
    foreach ($c in $changes) {
        if ($c.existed) { CopyFile (SafeTarget $c.path) (PathAt $backup $c.path) }
    }
    if (Test-Path -LiteralPath $manifest -PathType Leaf) { CopyFile $manifest (Join-Path $backup 'previous-manifest.json') }
    ConvertTo-Json -InputObject @($changes) -Depth 4 | Set-Content -LiteralPath (Join-Path $backup 'changes.json') -Encoding UTF8
    Write-Host "Zaloha: $backup"
    foreach ($c in $changes) {
        $dst = SafeTarget $c.path
        $applied += $c
        if ($c.action -eq 'delete') { Remove-Item -LiteralPath $dst -Force }
        else { CopyFile (PathAt $snapshot $c.path) $dst }
    }
    $manifestChanged = $true
    @{version=1; repo='Skalda555/aeon'; commit=$sha; files=@($files)} | ConvertTo-Json -Depth 4 | Set-Content -LiteralPath $manifest -Encoding UTF8
    Write-Host 'HOTOVO: zdrojove soubory na NAS jsou aktualizovany.' -ForegroundColor Green
    Write-Host 'V DSM: Stop projektu, Build, Start. Overte stav healthy a dashboard.'
    Write-Host 'Nepouzivejte Clean/Delete. BAT neprovadi Docker build ani Git push.'
    exit 0
} catch {
    Write-Host "CHYBA: $($_.Exception.Message)" -ForegroundColor Red
    if ($applied.Count -gt 0 -or $manifestChanged) {
        Write-Host 'Pokousim se vratit puvodni soubory...'
        try {
            for ($i=$applied.Count-1; $i -ge 0; $i--) {
                $c=$applied[$i]; $dst=SafeTarget $c.path
                if ($c.existed) { CopyFile (PathAt $backup $c.path) $dst }
                elseif (Test-Path -LiteralPath $dst -PathType Leaf) { Remove-Item -LiteralPath $dst -Force }
            }
            if ($manifestChanged) {
                $previous = Join-Path $backup 'previous-manifest.json'
                if (Test-Path -LiteralPath $previous) { CopyFile $previous $manifest }
                elseif (Test-Path -LiteralPath $manifest -PathType Leaf) { Remove-Item -LiteralPath $manifest -Force }
            }
            Write-Host 'Puvodni soubory obnoveny.'
        } catch { Write-Host "Obnova selhala: $($_.Exception.Message)" -ForegroundColor Red }
    }
    if ($backup) { Write-Host "Zaloha: $backup" }
    exit 1
} finally {
    if (Test-Path -LiteralPath $stage) { Remove-Item -LiteralPath $stage -Recurse -Force -ErrorAction SilentlyContinue }
}
