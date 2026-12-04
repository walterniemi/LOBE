# NEXUS N20-01 — native SF20-dev implementation

Pinned upstream 96b1f64ec4b4bf725e6e5443fe99d14bac003f81, NNUE nn-cffaa7088d7d.nnue, baseline bench 1473344. Four independent arms; each patch targets pristine source, never stack. Tooling adapted from QUINTET-RD (72df47c026020f4517554fb20204542b14410911), with mandatory full net hash, dynamic audit arm count, rank-change gate, explicit fixed-node budgets and separate frozen outputs. Design: ../DESIGN.md.

Status: source implementation, exact pinned patch contexts verified by simulated application; **native compile, real git apply, bench, perft, UCI and activation audits not yet executed**. Standalone helper compiled and passed in COMP/OFF/COUNT with GCC 14.2.0; tested file blob hashes matched repository. See SOURCE_VALIDATION.json. No strength claim. No 384 arm by default. COUNT counters are single-thread diagnostic only. Rank displacement compares complete quiet-stage sequence on copies with native partial sort and good/bad threshold, excluding TT; does not claim each move is searched. Hist/score/gap/depth totals are descriptive marginal strata, not a full cross-tab. Cutoff/re-search telemetry and controlled NPS benchmark still required before competitive promotion. Local and cloud builds need their own manifest/audit. Historical QUINTET passes are not NEXUS passes.

## Commands (from checkout root; no auto-launch)

```powershell
$D = "engines/nexus/sf20/N20-01"
$Src = "research/engine/upstream/stockfish20-dev-20261130"
git submodule update --init -- $Src
py -3 -u "$D/build.py" --source $Src --net $Net --network-sha256 $VerifiedNetSHA --out $NewBuild --make $Make --cxx g++ --arch native --jobs 8
py -3 -u "$D/activation_audit.py" --build $NewBuild --positions $DiagnosticEPD --out $NewAudit --count 128 --workers 4
```

Build creates CONTROL + 12 twins, helper tests, apply/reverse/reapply, perft4, CONTROL/OFF bench and COUNT/COMP bench. Audit at 100K/1M requires OFF/CONTROL and COUNT/COMP normalized trace parity, actual rank displacement and changed traces per budget, natural context/depth/SEE contrast coverage. Failed gate stops study; no tuning against holdout. Additional Chess960/UCI stop/tactical tests specified in DESIGN.md still require execution.

Stage 1 (100K) and Stage 2 (500K or 1M) use separate frozen cohorts, explicit start/pairs/workers, full exclusions, output and approval. Example after approval:

```powershell
$Args = @("--build",$NewBuild,"--audit",$NewAudit,"--openings",$FrozenEPD,"--exclude",$PriorExclusions,"--out",$NewOut,"--start",$Start,"--pairs",$Pairs,"--nodes","100000","--workers",$Workers)
py -3 -u "$D/arena.py" @Args
py -3 -u "$D/arena.py" @Args --pilot --run
# Inspect pilot before:
py -3 -u "$D/arena.py" @Args --run
```

Preview does not play. STOP drains; resume same frozen plan. Stage 2 requires new plan/output and independent cohorts; use --nodes 500000 or 1000000. Exact-root checks are not a lineage guarantee. Compare arms on common complete pairs. No timed laptop games: runner nodes-only.

Stage 3 is cloud-only and needs separate genuine-clock Fastchess integration and approval (60+0.6 then 180+1.8). Do not use fixed milliseconds as a clock substitute. No cloud provisioning or game execution included. DEPENDENCY combinations forbidden without preregistered factorial.
