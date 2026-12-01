# Dedicated N003 research console. No menus or automatic Git operations.
[CmdletBinding()]
param(
    [ValidateRange(1,100)]
    [int]$Roots = 100,
    [switch]$NormalPriority
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$Runner = Join-Path $PSScriptRoot 'run_batch.py'
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path

# Prefer the interpreter that completed N002/N003, with a dependency check.
$Python = $null
$Prefix = @()
foreach ($Name in @('py','python')) {
    $Candidate = Get-Command $Name -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $Candidate) { continue }
    $ProbePrefix = @()
    if ($Name -eq 'py') { $ProbePrefix = @('-3') }
    & $Candidate.Source @ProbePrefix -c 'import sys,chess,numpy; assert sys.version_info >= (3,10)' 2>$null
    if ($LASTEXITCODE -eq 0) {
        $Python = $Candidate.Source
        $Prefix = $ProbePrefix
        break
    }
}
if (-not $Python) { throw 'No Python 3.10+ with python-chess and numpy found. Use the existing N003 environment.' }
$Priority = 'below-normal'
if ($NormalPriority) { $Priority = 'normal' }
$Code = 1
Push-Location $RepoRoot
try {
    & $Python @Prefix -u $Runner --priority $Priority n003 --roots $Roots
    $Code = $LASTEXITCODE
} finally {
    Pop-Location
}
exit $Code
