<#
.SYNOPSIS
  Run several candidates' matches at once, sharing one worker budget, plus one scoreboard that refreshes
  every 10 finished games.
.EXAMPLE
  .\Run-Parallel.ps1                                   # the 4 enhanced engines, 12 workers total (3 each)
  .\Run-Parallel.ps1 -Workers 16                       # 4 each
  .\Run-Parallel.ps1 -Candidates DISSENT-G3P,DEFER-G2I -Workers 12
.NOTES
  Each match runs in its own window (Run-Arena.ps1) and stops at the screen rule: the first -MaxPairs
  opening pairs (default 700 = 1,400 games). Close a match window or press Ctrl+C in it to pause that match;
  run this script again to resume unfinished matches (finished ones are skipped). At fixed nodes the
  worker split changes only speed, never results.
  -Smoke runs the same machinery hidden in the arena-v1-smoke folder (4-pair matches) and waits for it.
#>
param(
    [string[]]$Candidates = @("DISSENT-G3P", "DISSENT-G3X", "DEFER-G2I", "ANCHOR-G2P"),
    [int]$Workers = 12,
    [int]$MaxPairs = 700,
    [string]$Arena = "C:\Users\walte\chessprogram\LOBE-Arena",
    [int]$EveryGames = 10,
    [switch]$Smoke
)
$ErrorActionPreference = "Stop"
$Here = $PSScriptRoot
$Root = if ($Smoke) { "arena-v1-smoke" } else { "arena-v1" }
$todo = @($Candidates | Where-Object { -not (Test-Path "$Arena\$Root\$_\DONE") })
if (-not $todo) { Write-Host "All requested candidates are finished."; exit 0 }
$per = [math]::Max(1, [math]::Floor($Workers / $todo.Count))
Write-Host "Starting $($todo.Count) matches, $per workers each ($($per * $todo.Count) concurrent games), screen $MaxPairs pairs"
$procs = @()
foreach ($c in $todo) {
    $argLine = "-ExecutionPolicy Bypass -File `"$Here\Run-Arena.ps1`" -Candidate $c -Workers $per " +
               "-MaxPairs $MaxPairs -Arena `"$Arena`" -NoScoreboard"
    if ($Smoke) {
        $procs += Start-Process powershell.exe -ArgumentList "$argLine -Smoke" -WorkingDirectory $Here -WindowStyle Hidden -PassThru
    } else {
        Start-Process powershell.exe -ArgumentList "-NoExit $argLine" -WorkingDirectory $Here
    }
    Write-Host "  launched $c"
}
# Wait until at least one match holds its lock, then open the shared scoreboard.
$deadline = (Get-Date).AddMinutes(2)
while (-not ($todo | Where-Object { Test-Path "$Arena\$Root\$_\RUNNING" }) -and (Get-Date) -lt $deadline) { Start-Sleep 2 }
$board = "-3 -I -B `"$Here\scoreboard.py`" --arena `"$Arena`" --root $Root --spec `"$Here\arena-spec-v1.json`" " +
         "--every-games $EveryGames --until-idle --max-pairs $MaxPairs"
if ($Smoke) {
    $sb = Start-Process py -ArgumentList $board -WorkingDirectory $Here -WindowStyle Hidden -PassThru `
          -RedirectStandardOutput "$Arena\$Root\scoreboard-watch.out"
    $procs | Wait-Process
    $sb | Wait-Process -Timeout 120 -ErrorAction SilentlyContinue
    Write-Host "Smoke finished."
} else {
    Start-Process py -ArgumentList $board -WorkingDirectory $Here
    Write-Host "Scoreboard opened (refreshes every $EveryGames finished games). This window can be closed."
}
