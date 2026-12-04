# LOBE-20 NEXTGEN

Five native source successors and CONTINUUM offline research tools.
See DESIGN.md for mathematics, controls, limitations and interpretation.
The current LOBE20-QUINTET files and frozen competitions are unchanged.

## Fetch (from LOBE root, PowerShell)

```powershell
git fetch origin research/lobe20-nextgen
git worktree add --detach ../LOBE20-NEXTGEN origin/research/lobe20-nextgen
cd ../LOBE20-NEXTGEN
git submodule update --init -- research/engine/upstream/stockfish20-dev-20261130
$D = "research/engine/experiments/LOBE20-NEXTGEN"
$Source = "research/engine/upstream/stockfish20-dev-20261130"
$Build = "$HOME/chessprogram/LOBE-Arena/lobe20-nextgen-build-v1"
$Net = "$HOME/chessprogram/LOBE-SF20/research/engine/upstream/stockfish20-dev-20261130/src/nn-cffaa7088d7d.nnue"
$env:Path = "C:\msys64\ucrt64\bin;C:\msys64\usr\bin;$env:Path"
Test-Path $Net
```

## Build only when ready

Adjust Net to the actual pinned network. Output directory must not exist.
The default compiles CONTROL plus 5 x 3 twins (COMP, OFF, COUNT).
Append --parent-controls to additionally compile 5 exact parent references
and 5 incremental OFF twins, required for direct parent comparisons.
The build can occupy substantial disk space.

```powershell
py -3 -u "$D/build.py" --source "$Source" --net "$Net" --out "$Build" --make "C:\msys64\usr\bin\make.exe" --cxx "C:\msys64\ucrt64\bin\g++.exe" --arch native --jobs 8
```

Ubuntu: use python3 and native make/g++ (default), identical pinned NNUE/source.
Build logs and manifest are generated locally; no existing worktree is patched.
Any failed gate requires investigation, not a bypass.

## Activation

Install python-chess in your Python environment if necessary. Choose an independent
diagnostic FEN/EPD cohort (not the new match openings).

```powershell
$Diag = "C:/path/to/diagnostic-positions.epd"
$Audit = "$Build/activation-audit.json"
py -3 -u "$D/activation_audit.py" --build "$Build" --positions "$Diag" --out "$Audit" --count 128 --workers 4
```

Require native perft4, S020 default bench 1473344, OFF parity, COUNT parity,
successor-specific activation and trace differentiation. Optional PARENT/REF
parity also required for direct lineage comparison. Do not race COUNT.

## Arena (explicit authorization)

Supply the frozen opening file, a new one-based start index, and explicit exclusion
files for all old cohorts including QUINTET. JSON plans with an openings array
are accepted as exclusion sources. No new opening block has been allocated here.
The following placeholders must be set before execution.

```powershell
$Openings = "C:/path/to/frozen-openings.epd"
$Exclude = "C:/path/to/all-prior-fen4.txt"
$Start = Read-Host "Predeclared unused one-based opening record"
$Out = "$HOME/chessprogram/LOBE-Arena/lobe20-nextgen-native-v1"
$Common = @("--build",$Build,"--audit",$Audit,"--openings",$Openings,"--exclude",$Exclude,"--out",$Out,"--start",$Start,"--pairs","700","--workers","12","--opponent","native")
py -3 -u "$D/arena.py" @Common
# After review, run the pilot:
py -3 -u "$D/arena.py" @Common --pilot --run
# Then, only if authorized, complete the frozen plan:
py -3 -u "$D/arena.py" @Common --run
```

Use --opponent parent with independently verified REF/PARENT controls and a
separate frozen output/unused opening block. Default screen: 700 pairs per arm,
100K nodes, 1 thread, 32 MiB hash. No evaluation-based adjudication.
Archive all receipts, PGNs, move telemetry, manifest, audit, plan and summary.
STOP drains workers, and accepted games are preserved for resumption.

## CONTINUUM (read-only analysis of completed games)

No native engine or draw avoidance policy. First collect actual repetition
cases and legal alternatives:

```powershell
$PGN = "C:/path/to/completed-games.pgn"
py -3 -u "$D/continuum.py" --pgn "$PGN" --out "$HOME/chessprogram/LOBE-Arena/continuum-census-v1"
```

Optional deeper fixed-depth referee probes: add --engine with an exact UCI binary,
--max-probes 12 --depths 20 24 to a fresh output path. This can be expensive
because all legal root moves are examined at each depth. Preserve the engine
network/configuration externally along with the report. No such probe was
executed while creating this branch.

## Verification

source-verification.json records 62 patch hunks checked against upstream and
reversed in memory, plus passed GCC helper tests (COMP/OFF/COUNT/PARENT).
Native builds and engine-level tests remain pending. Python runtime integration
and CONTINUUM analysis also remain untested in the authoring environment.
