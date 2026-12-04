<#
.SYNOPSIS
  Run (or resume) one candidate's SPRT match against S000 under the frozen ARENA spec.
.EXAMPLE
  .\Run-Arena.ps1 -Candidate DISSENT-G1 -Workers 12
  .\Run-Arena.ps1 -Candidate DISSENT-G1 -Smoke          # 4-pair functional check in a separate folder
.NOTES
  Re-running the same command resumes an interrupted match from fastchess's saved state.
  Press Ctrl+C to pause. Binaries, network and openings are hash-verified before and after every session.
#>
param(
    [string]$Candidate = "DISSENT-G1",
    [int]$Workers = 12,
    [string]$Arena = "C:\Users\walte\chessprogram\LOBE-Arena",
    [switch]$Smoke,
    [switch]$NoScoreboard,
    # Screen rule (owner decision 2026-12-04): stop after the first N opening pairs, about ±10 Elo at 95%.
    # An earlier SPRT decision also ends the match. 0 = SPRT only.
    [int]$MaxPairs = 700
)
$ErrorActionPreference = "Stop"
$Here = $PSScriptRoot
$Spec = Get-Content -Raw "$Here\arena-spec-v1.json" | ConvertFrom-Json
$FastChess = "$Arena\fastchess\fastchess-windows-x86-64\fastchess.exe"
$NetName = "nn-1a298aa575a0.nnue"

function Assert-Hash([string]$Path, [string]$Expected, [string]$Label) {
    $actual = (Get-FileHash -Algorithm SHA256 $Path).Hash.ToLower()
    if ($actual -ne $Expected) { throw "Hash mismatch for $Label ($Path)" }
}
function Assert-Inputs {
    foreach ($name in @($Spec.reference, $Candidate)) {
        $e = $Spec.engines.$name
        if (-not $e) { throw "Unknown engine $name; known: $($Spec.queue -join ', ')" }
        Assert-Hash $e.exe $e.sha256 $name
        Assert-Hash (Join-Path (Split-Path $e.exe) $NetName) $Spec.network_sha256 "$name network"
    }
    Assert-Hash $Spec.openings.file $Spec.openings.sha256 "openings"
}

if ($Workers -lt 1) { throw "Workers must be positive" }
$Rounds = if ($Smoke) { 4 } else { [int]$Spec.sprt.cap_rounds }
$Out = Join-Path $Arena ($(if ($Smoke) { "arena-v1-smoke" } else { "arena-v1" })) | Join-Path -ChildPath $Candidate
New-Item -ItemType Directory -Force $Out | Out-Null
$Lock = "$Out\RUNNING"; $State = "$Out\state.json"; $Pgn = "$Out\games.pgn"; $Log = "$Out\fastchess.out"
if (Test-Path "$Out\DONE") { Write-Host "$Candidate already finished:"; Get-Content "$Out\DONE"; exit 0 }
if (Test-Path $Lock) { throw "$Lock exists: another session is running this match (delete it only if none is)." }

Assert-Inputs
$Screen = @()
if ($MaxPairs -gt 0) { $Screen = @("--max-pairs", "$MaxPairs") }
function Test-ScreenReached {
    if ($MaxPairs -le 0 -or -not (Test-Path $Pgn)) { return $false }
    & py -3 -I -B "$Here\summarize.py" --run $Out --spec "$Here\arena-spec-v1.json" --candidate $Candidate @Screen --check | Out-Null
    return ($LASTEXITCODE -eq 0)
}
function Complete-Match([string]$How) {
    & py -3 -I -B "$Here\summarize.py" --run $Out --spec "$Here\arena-spec-v1.json" --candidate $Candidate @Screen
    $summary = Get-Content -Raw "$Out\summary.json" | ConvertFrom-Json
    "finished $(Get-Date -Format o); $How; fastchess $($summary.fastchess.accepted); Elo $([math]::Round($summary.elo,1)) +/- $([math]::Round(1.96*$summary.elo_se,1)); games $($summary.games)" | Set-Content "$Out\DONE"
    Write-Host "DONE: $Candidate ($How)"
}
if (Test-ScreenReached) { Complete-Match "screen of $MaxPairs pairs"; exit 0 }
$Ref = $Spec.engines.($Spec.reference); $Cand = $Spec.engines.$Candidate
$c = $Spec.conditions; $s = $Spec.sprt
if (Test-Path $State) {
    Write-Host "Resuming $Candidate from $State"
    $FcArgs = @("-config", "file=$State", "outname=$State")
} else {
    Write-Host "Starting $Candidate vs $($Spec.reference): up to $Rounds opening pairs, $Workers workers"
    $FcArgs = @(
        "-engine", "cmd=$($Cand.exe)", "name=$Candidate", "dir=$(Split-Path $Cand.exe)",
        "-engine", "cmd=$($Ref.exe)", "name=$($Spec.reference)", "dir=$(Split-Path $Ref.exe)",
        "-each", "proto=uci", "nodes=$($c.nodes)", "tc=$($c.safety_tc)", "option.Threads=$($c.threads)",
        "option.Hash=$($c.hash_mb)", "option.MultiPV=1", "option.SyzygyProbeLimit=0", "option.Ponder=false",
        "-openings", "file=$($Spec.openings.file)", "format=epd", "order=sequential",
        "-rounds", "$Rounds", "-repeat", "-concurrency", "$Workers", "-maxmoves", "$($c.maxmoves)",
        "-sprt", "elo0=$($s.elo0)", "elo1=$($s.elo1)", "alpha=$($s.alpha)", "beta=$($s.beta)", "model=$($s.model)",
        "-pgnout", "file=$Pgn", "nodes=true", "seldepth=true", "nps=true", "hashfull=true", "timeleft=true", "append=true",
        "-config", "outname=$State", "-autosaveinterval", "1", "-recover",
        "-ratinginterval", "50", "-report", "penta=true", "-log", "file=$Out\fastchess.log", "level=warn"
    )
    [ordered]@{ candidate = $Candidate; reference = $Spec.reference; workers = $Workers; rounds = $Rounds
                spec_sha256 = (Get-FileHash -Algorithm SHA256 "$Here\arena-spec-v1.json").Hash.ToLower()
                fastchess_sha256 = (Get-FileHash -Algorithm SHA256 $FastChess).Hash.ToLower()
                started = (Get-Date).ToString("o"); smoke = [bool]$Smoke } | ConvertTo-Json | Set-Content "$Out\run.json"
}

New-Item -ItemType File $Lock | Out-Null
$Root = Split-Path (Split-Path $Out) -Leaf
$Board = @("-3", "-I", "-B", "$Here\scoreboard.py", "--arena", $Arena, "--root", $Root, "--spec", "$Here\arena-spec-v1.json")
if (-not $NoScoreboard -and -not $Smoke) {
    # Separate window so parsing never delays fastchess; refreshes every 10 finished games and closes its
    # loop once no match under this run folder is running.
    $watch = "-3 " + ($Board[1..($Board.Count - 1)] + @("--every-games", "10", "--until-idle", "--max-pairs", "$MaxPairs") | ForEach-Object { '"{0}"' -f $_ }) -join " "
    Start-Process py -ArgumentList $watch
}
$Utf8 = New-Object System.Text.UTF8Encoding($false)  # one encoding across sessions (Tee-Object would mix UTF-16)
$Watcher = $null
if ($MaxPairs -gt 0) {
    $Watcher = Start-Job -ScriptBlock {
        param($script, $cand, $pairs, $arena, $smoke)
        if ($smoke) { & $script -Candidate $cand -MaxPairs $pairs -Arena $arena -PollSeconds 5 -Smoke }
        else { & $script -Candidate $cand -MaxPairs $pairs -Arena $arena }
    } -ArgumentList "$Here\Stop-AtPairs.ps1", $Candidate, $MaxPairs, $Arena, [bool]$Smoke
}
try {
    & $FastChess @FcArgs 2>&1 | ForEach-Object {
        $line = "$_"
        Write-Host $line
        [IO.File]::AppendAllText($Log, $line + "`n", $Utf8)
    }
    $code = $LASTEXITCODE
} finally {
    Remove-Item $Lock -ErrorAction SilentlyContinue
    if ($Watcher) { Stop-Job $Watcher -ErrorAction SilentlyContinue; Remove-Job $Watcher -Force -ErrorAction SilentlyContinue }
}
Assert-Inputs
$text = [IO.File]::ReadAllText($Log, $Utf8)
if (Test-ScreenReached) {
    Complete-Match "screen of $MaxPairs pairs"
} elseif ($code -eq 0 -and ($text -match "H[01] was accepted" -or $text -match "Finished match")) {
    Complete-Match "fastchess finished (SPRT decision or round cap)"
} else {
    & py -3 -I -B "$Here\summarize.py" --run $Out --spec "$Here\arena-spec-v1.json" --candidate $Candidate @Screen
    Write-Host "Paused or interrupted (exit $code). Run the same command to resume."
}
& py @Board
