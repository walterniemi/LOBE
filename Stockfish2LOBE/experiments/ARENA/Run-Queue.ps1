<#
.SYNOPSIS
  Run the frozen ARENA queue in order: DISSENT-G1 (CONF-A) first, then the four RD-002 enhanced engines.
.EXAMPLE
  .\Run-Queue.ps1 -Workers 12
  .\Run-Queue.ps1 -Workers 12 -Candidates DISSENT-G3P,DEFER-G2I
  .\Run-Queue.ps1 -Workers 12 -MaxPairs 0          # SPRT only, no 700-pair screen
.NOTES
  Finished candidates are skipped; an interrupted one resumes. Stops at the first candidate that does not finish.
#>
param(
    [int]$Workers = 12,
    [string[]]$Candidates,
    [string]$Arena = "C:\Users\walte\chessprogram\LOBE-Arena",
    [int]$MaxPairs = 700  # screen rule: first 700 opening pairs (1,400 games) per candidate (about +/-10 Elo at 95%)
)
$ErrorActionPreference = "Stop"
$Spec = Get-Content -Raw "$PSScriptRoot\arena-spec-v1.json" | ConvertFrom-Json
if (-not $Candidates) { $Candidates = $Spec.queue }
foreach ($c in $Candidates) {
    & "$PSScriptRoot\Run-Arena.ps1" -Candidate $c -Workers $Workers -Arena $Arena -MaxPairs $MaxPairs
    if (-not (Test-Path "$Arena\arena-v1\$c\DONE")) { Write-Host "Queue stopped at $c (not finished)."; exit 1 }
}
& py -3 -I -B "$PSScriptRoot\report.py" --arena $Arena --spec "$PSScriptRoot\arena-spec-v1.json"
