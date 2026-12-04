<#
.SYNOPSIS
  Run (or resume) the LOBE-20 QUINTET screen: five SF20 arms versus S020, 700 opening pairs each
  (7,000 games), 100K nodes per move, with a scoreboard window that refreshes every 10 games.
.EXAMPLE
  .\Run-Quintet.ps1                 # 12 workers: pilot first (10 games) if not yet played, then the full screen
  .\Run-Quintet.ps1 -Smoke          # one game in a fresh folder under LOBE-Arena\lobe20-quintet-smoke
.NOTES
  Pause: create an empty file named STOP in the output folder (running games finish, nothing is lost),
  or press Ctrl+C. Resume: delete STOP and run the same command; accepted games are kept.
  At fixed nodes the worker count changes only speed, never a game: it may differ on resume.
  Competition rules: a game ends on checkmate, stalemate, insufficient material, an actual threefold
  repetition, the 50-move rule, or as a draw at the 300-ply cap (as in the SF19 fastchess Arena).
#>
param(
    [int]$Workers = 12,
    [string]$Arena = "C:\Users\walte\chessprogram\LOBE-Arena",
    [string]$Build = "",
    [string]$Out = "",
    [int]$EveryGames = 10,
    [switch]$NoScoreboard,
    [switch]$Smoke
)
$ErrorActionPreference = "Stop"
$Here = $PSScriptRoot
if (-not $Build) { $Build = "$Arena\lobe20-quintet-build-v3" }
if (-not $Out) {
    $Out = if ($Smoke) { "$Arena\lobe20-quintet-smoke\" + (Get-Date -Format "yyyyMMdd-HHmmss") } else { "$Arena\lobe20-quintet-100k-v1" }
}
$Pairs = if ($Smoke) { 1 } else { 700 }
if (Test-Path "$Out\RUNNING") { throw "$Out\RUNNING exists: another session is running this screen (delete it only if none is)." }
if (Test-Path "$Out\STOP") { throw "$Out\STOP exists: delete it to resume." }

$Common = @("-3", "-u", "$Here\arena.py", "--build", $Build, "--audit", "$Build\activation-audit.json",
            "--openings", "$Arena\arena-openings-v1.epd", "--exclude", "$Arena\rd001-offline\exclusions-fen4.txt",
            "--out", $Out, "--start", "12501", "--pairs", "$Pairs", "--nodes", "100000", "--workers", "$Workers")
& py @Common                                   # validation only: hashes, audit, openings, planned game count
if ($LASTEXITCODE) { throw "Validation failed; nothing was started." }

if ($Smoke) {                                  # one game, then one scoreboard render
    & py @Common --pilot --run --limit 1
    if ($LASTEXITCODE) { throw "Smoke game failed; see $Out\games" }
    & py -3 -u "$Here\scoreboard.py" --out $Out
    Write-Host "Smoke check passed: one game played and scored in $Out"
    exit 0
}

if (-not $NoScoreboard) {
    Start-Process py -ArgumentList ('-3 -u "{0}\scoreboard.py" --out "{1}" --every-games {2} --until-idle' -f $Here, $Out, $EveryGames)
}
$pilot = @(Get-ChildItem "$Out\games\001-*\accepted.json" -ErrorAction SilentlyContinue).Count
if ($pilot -lt 10) {
    Write-Host "Pilot: one reversed pair per arm (10 games)"
    & py @Common --pilot --run
    if ($LASTEXITCODE) { throw "Pilot failed; inspect $Out\games before resuming." }
}
Write-Host "Screen: $(2 * 5 * $Pairs) games, $Workers workers"
& py @Common --run
$code = $LASTEXITCODE
$s = if (Test-Path "$Out\summary.json") { Get-Content -Raw "$Out\summary.json" | ConvertFrom-Json } else { $null }
if (-not $code -and $s -and $s.accepted -eq $s.scheduled) { Write-Host "Screen complete: $Out\summary.json" }
else { Write-Host "Paused, stopped or failed (exit $code). Delete STOP if present and run the same command to resume." }
