<#
.SYNOPSIS
  Screen rule: stop a candidate's match once the first N opening pairs (frozen order) are complete.
.EXAMPLE
  .\Stop-AtPairs.ps1 -Candidate DISSENT-G1              # attach to a match that is already running
.NOTES
  Run-Arena.ps1 starts this automatically when -MaxPairs is above 0. It stops only the fastchess process
  of this candidate's match (and its engines); other matches and jobs are untouched. Games beyond the first
  N openings are excluded from the result by the pre-declared rule.
#>
param(
    [Parameter(Mandatory)] [string]$Candidate,
    [int]$MaxPairs = 700,
    [string]$Arena = "C:\Users\walte\chessprogram\LOBE-Arena",
    [int]$PollSeconds = 30,
    [switch]$Smoke
)
$Here = $PSScriptRoot
$Out = Join-Path $Arena ($(if ($Smoke) { "arena-v1-smoke" } else { "arena-v1" })) | Join-Path -ChildPath $Candidate
$Spec = "$Here\arena-spec-v1.json"
Write-Host "Watching $Candidate until the first $MaxPairs pairs are complete (checks every $PollSeconds s)"
while ($true) {
    if (Test-Path "$Out\games.pgn") {
        & py -3 -I -B "$Here\summarize.py" --run $Out --spec $Spec --candidate $Candidate --max-pairs $MaxPairs --check | Out-Host
        if ($LASTEXITCODE -eq 0) {
            # Marker first: the runner stops this watcher as soon as fastchess exits.
            "reached $MaxPairs pairs at $(Get-Date -Format o)" | Set-Content "$Out\SCREEN-REACHED"
            $procs = Get-CimInstance Win32_Process -Filter "Name='fastchess.exe'" |
                     Where-Object { $_.CommandLine -and $_.CommandLine.Contains($Out + "\") }
            foreach ($p in $procs) { & taskkill /PID $p.ProcessId /T /F | Out-Null }
            Write-Host "Screen complete: stopped $($procs.Count) fastchess process(es) for $Candidate."
            break
        }
    }
    if (-not (Test-Path "$Out\RUNNING") -and (Test-Path "$Out\DONE")) { Write-Host "Match already finished."; break }
    Start-Sleep -Seconds $PollSeconds
}
