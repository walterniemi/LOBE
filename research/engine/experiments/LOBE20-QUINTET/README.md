# LOBE-20 QUINTET

Five independent native ports against the pinned November 30 Stockfish development
snapshot. Read DESIGN.md before running. The original S000 branch, SF20 source
submodule, frozen binaries and ongoing tournaments are not modified.

## Windows quickstart (PowerShell)

From the original LOBE checkout, make a new worktree; do not switch branches inside
an active tournament workspace. If this worktree already exists, use a fresh name.

```powershell
git fetch origin research/lobe20-quintet
git worktree add --detach ../LOBE20-QUINTET origin/research/lobe20-quintet
cd ../LOBE20-QUINTET
git submodule update --init -- research/engine/upstream/stockfish20-dev-20261130
$D = "research/engine/experiments/LOBE20-QUINTET"
$Source = "research/engine/upstream/stockfish20-dev-20261130"
$Arena = "$HOME/chessprogram/LOBE-Arena"
$Build = "$Arena/lobe20-quintet-build-v1"
$Net = "$HOME/chessprogram/LOBE-SF20/research/engine/upstream/stockfish20-dev-20261130/src/nn-cffaa7088d7d.nnue"
$env:Path = "C:\msys64\ucrt64\bin;C:\msys64\usr\bin;$env:Path"
py -3 -u "$D/build.py" --source "$Source" --net "$Net" --out "$Build" --make "C:\msys64\usr\bin\make.exe" --cxx g++ --arch native --jobs 8
```

Windows notes (found during verification, 2026-12-04): pass `--cxx g++` with ucrt64 first on Path;
a backslash compiler path is mangled by make's shell. With a global `core.autocrlf=true` the patches
check out with CRLF and fail to apply; restore their committed LF bytes (for each file:
`git show HEAD:<file> > <file>`) or add a `.gitattributes` with `*.patch -text`. The verified
build is `LOBE-Arena\lobe20-quintet-build-v3` (16 builds, all gates and the activation audit passed).

## Run the screen (PowerShell)

```powershell
cd research\engine\experiments\LOBE20-QUINTET
.\Run-Quintet.ps1 -Smoke      # one game in a fresh folder: checks the whole chain
.\Run-Quintet.ps1             # pilot (10 games) if not yet played, then the 7000-game screen
```

The launcher validates the plan, opens a scoreboard window that refreshes every 10 accepted games
(`scoreboard.py`, also writes `scoreboard.md` in the output folder), runs the pilot once, then the
screen. Pause: create a file named STOP in the output folder, or Ctrl+C. Resume: delete STOP and run
the same command. At fixed nodes the worker count changes only speed, never a game, so -Workers
may differ on resume; everything else in plan.json must match. Cloud runs: see cloud/README.md.

Set Net to your actual verified SF20 network if stored elsewhere. build.py checks
the full file hash and filename prefix, clones pinned sources into separate new
Git repositories, applies/reverses/reapplies each patch and builds CONTROL plus
15 twins. It checks perft4, default bench, OFF bench, COUNT bench and records
executable, network and patch fingerprints. Output directory must not exist.
A failed build leaves logs and partial manifest; fix the cause and use a new
output directory. Never bypass a failed gate. The default bench gate is 1473344.
Compilation may use substantial disk space (each isolated source tree has its own
network). The compiler and native architecture must be identical for all builds.

## Activation audit

Install python-chess in the Python environment if not already present.
Supply a diagnostic EPD/FEN file (not the competitive cohort). Default 128 unique
positions at 100K and 1M; audit uses four workers, each with one active search at a
time. Reduce workers if memory is constrained. For all five arms it verifies
OFF/CONTROL and COUNT/COMP deterministic normalized UCI traces and records counters.

```powershell
$Audit = "$Build/activation-audit.json"
$Diag = "C:/path/to/diagnostic-positions.epd"
py -3 -u "$D/activation_audit.py" --build "$Build" --positions "$Diag" --out "$Audit" --count 128 --workers 4
```

A sparse arm can need a larger independent diagnostic sample. Do not remove
parity or activation checks. COUNT is descriptive only; it is not raced.

## Paired screen

Supply the Director's actual frozen opening file (EPD/FEN lines or JSON array).
Also supply explicit prior-cohort FEN4 exclusion files, including any SF19
experiments not represented by the first 12500 records. Repeat --exclude as needed.
The requested block is not shuffled or silently replaced; overlap is a hard error.
The pilot is the first reversed-color pair for each of the five arms and remains
in the frozen final plan. Without --run the arena only validates and prints the
planned game count. The final invocation resumes the same plan, skipping accepted
games. STOP file drains workers; remove it before resuming. Keep RUNNING lock
until all workers really exit; never run two arenas in the same output.

```powershell
$Openings = "C:/path/to/frozen-openings.epd"
$Exclude = "$Arena/rd001-offline/exclusions-fen4.txt"
$Out = "$Arena/lobe20-quintet-100k-v1"
$Common = @("--build",$Build,"--audit",$Audit,"--openings",$Openings,"--exclude",$Exclude,"--out",$Out,"--start","12501","--pairs","700","--nodes","100000","--workers","12")
py -3 -u "$D/arena.py" @Common
py -3 -u "$D/arena.py" @Common --pilot --run
py -3 -u "$D/arena.py" @Common --run
```

Archive build-manifest.json, activation-audit.json, plan.json, summary.json,
games.pgn, moves.jsonl and the immutable accepted attempts. The arena uses
python-chess rather than fastchess, under competition rules as in the SF19 fastchess Arena: a game
ends on checkmate, stalemate, insufficient material, a position that has actually occurred three times,
or 100 plies without capture or pawn move, and is a draw at the 300-ply cap. Draws are not claimed in
advance (owner decision 2026-12-04; replaced python-chess `claim_draw=True`).
Equal-time and other budgets need a separate output/plan and independent
confirmation cohort. No pooled SF19/SF20 estimates.

## Source and verification

All five patches target the pristine upstream root. DESIGN.md describes intervention
semantics and limitations. The current GitHub implementation is source-level;
local engine compilation and the required audit/pilot remain outstanding.
Do not start the 7000-game screen until these gates pass.
