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

function Invoke-Git([string[]]$GitArgs) {
    $result = & git.exe -C $root @GitArgs
    if ($LASTEXITCODE -ne 0) { throw "Git selhal: git $($GitArgs -join ' ')" }
    return $result
}

try {
    Write-Host '=== 0) PUSH NA GITHUB ===' -ForegroundColor Cyan

    if (-not (Get-Command git.exe -ErrorAction SilentlyContinue)) { throw 'Chybi git.exe v PATH.' }

    $origin = [string](Invoke-Git @('remote', 'get-url', 'origin'))
    if ($origin -notmatch '^(https://github\.com/|git@github\.com:|ssh://git@github\.com/)Skalda555/aeon(?:\.git)?/?$') {
        throw "Neocekavany git origin: $origin"
    }

    $branch = ([string](Invoke-Git @('rev-parse', '--abbrev-ref', 'HEAD'))).Trim()
    if (-not $branch -or $branch -eq 'HEAD') { throw 'Repozitar je v detached HEAD stavu. Prepnete se nejprve na vetev.' }

    Write-Host "Repozitar: $origin"
    Write-Host "Vetev:     $branch"
    Write-Host ''

    $statusLines = @(Invoke-Git @('status', '--porcelain'))
    $hasChanges = $statusLines.Count -gt 0

    if ($hasChanges) {
        Write-Host '== Necommitnute zmeny ==' -ForegroundColor Cyan
        foreach ($line in $statusLines) {
            Write-Host "  $line"
            $path = $line.Substring(3).Trim('"')
            if ($path -match '(^|/)(\.env($|\.)|github-token|secrets/|.*\.tar(\.partial)?$)') {
                throw "Bezpecnostni stop: v pracovni slozce je citlivy soubor nebo archiv ($path). Odstrante jej nebo pridejte do .gitignore pred pushem."
            }
        }
        Write-Host ''
        $msg = (Read-Host 'Zadejte zpravu commitu (prazdne = zrusit)').Trim()
        if (-not $msg) {
            Write-Host 'Zruseno, nic nebylo commitnuto ani pushnuto.' -ForegroundColor Yellow
            exit 0
        }
        if ((Read-Host "Commitnout vsechny zmeny do vetve '$branch' a pushnout na GitHub? Napiste ANO") -cne 'ANO') {
            Write-Host 'Zruseno, nic se nezmenilo.' -ForegroundColor Yellow
            exit 0
        }

        Invoke-Git @('add', '-A') | Out-Null
        Invoke-Git @('commit', '-m', $msg) | Out-Null
        Write-Host 'Commit vytvoren.' -ForegroundColor Green
    } else {
        Write-Host 'Pracovni slozka je cista (zadne necommitnute zmeny).'
    }

    Write-Host ''
    Write-Host "Nacitam stav z origin/$branch ..." -ForegroundColor Cyan
    & git.exe -C $root fetch --no-tags origin $branch 2>$null | Out-Null
    $remoteExists = ($LASTEXITCODE -eq 0)

    if ($remoteExists) {
        $behind = [int](Invoke-Git @('rev-list', '--count', "HEAD..origin/$branch"))
        if ($behind -gt 0) {
            Write-Host "origin/$branch je o $behind commit(u) napred -> provadim pull --rebase..." -ForegroundColor Yellow
            Invoke-Git @('pull', '--rebase', 'origin', $branch) | Out-Null
        }
        $ahead = [int](Invoke-Git @('rev-list', '--count', "origin/$branch..HEAD"))
        if ($ahead -eq 0) {
            Write-Host "Vetev '$branch' je uz aktualni s origin/$branch. Neni co pushovat." -ForegroundColor Green
            exit 0
        }
        Write-Host "Commity k odeslani ($ahead):" -ForegroundColor Cyan
        Invoke-Git @('log', '--oneline', "origin/$branch..HEAD") | ForEach-Object { Write-Host "  $_" }
    } else {
        Write-Host "Vetev '$branch' na GitHubu jeste neexistuje (vytvori se nova)." -ForegroundColor Yellow
    }

    if (-not $hasChanges) {
        Write-Host ''
        if ((Read-Host "Pushnout vetev '$branch' na GitHub? Napiste ANO") -cne 'ANO') {
            Write-Host 'Zruseno.' -ForegroundColor Yellow
            exit 0
        }
    }

    Write-Host ''
    Write-Host "Odesilam na origin/$branch ..." -ForegroundColor Cyan
    Invoke-Git @('push', '-u', 'origin', $branch) | Out-Null

    Write-Host ''
    Write-Host "HOTOVO: vetev '$branch' je pushnuta na GitHub." -ForegroundColor Green
    if ($branch -eq 'main') {
        Write-Host 'Dalsi krok: 1-build.bat (sestavi aktualni origin/main na PC).'
    } else {
        Write-Host "Otevrete PR do main na: https://github.com/Skalda555/aeon/pull/new/$branch"
        Write-Host 'Po slouceni do main spustte 1-build.bat.'
    }
    exit 0
} catch {
    Write-Host "CHYBA: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}
