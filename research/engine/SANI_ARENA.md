# Shared SANI Arena integration

Origin: QREL Generation II f9b51326eca143f13e5346343de0d5adb7101064. Entire native builder,
affinity helper, resource probe, single-game scheduler, LobbyChess review
implementation, pinned JS classifier, checkpoint logic and D30 exporter
are inherited from that branch. SANI research and current Forge tooling
copied by existing Git blob identities from d8fbc52485e307d76543edea688af2f268b89760 and 0e180e08131eed46612db494aad3d40948bcf52d.
No changes to any existing branch. No engine runs.

Enhancement: lightweight live.json and console scoreboard on each completion
or every ten seconds. No repeated full PGN scan/bootstrap in the live loop.
Track active game/review slots, review backlog, checkpointed qualified
positions and actual checkpointed review nodes. The review classifier is
unchanged. Results in progress are not rated as completed games.
Ctrl+C stops admissions; running games and current review work drain
(review workers retain their existing batch deadline). STOP in the study
folder stops new game/review admission; reviews/STOP stops review work.

Existing Generation II build and resource probe remain prerequisites:
see engines/quantum/generation2/README.md. Same measured affinity policy,
four game slots + four review processes, single engine thread, same D15
MultiPV2 and D20 Great verification. Choose CPU indices by hardware,
not arbitrary defaults. No physical isolation or thermal guarantee.

Optional Forge profile uses the exact four frozen exported networks and
same SmallNet executable (per-engine EvalFile); stock SF19 full network
remains the separate reviewer. No model retraining. Uses a NEW output
folder, not an existing Forge tournament. Excludes recorded training
positions and prior frozen opening cohorts. Do not rerun existing
tournaments just to test this integration.

Preview (after assets and matching resource probe already exist):
  py -3 -u engines/quantum/generation2/run_generation2.py --game-cpus 0,1,2,3 --review-cpus 4,5,6,7

Forge profile: add --forge-export PATH (and --forge-engine PATH if moved).
Add --run --batch-seconds 240 only to start a NEW study intentionally.
Default output is sani-qrel-live-v1 or sani-forge-live-v1; original studies
are explicitly protected. Review-only drains accepted jobs in the same
new study. Node.js and pinned LobbyChess source checkout required.
The stock resource probe is a throughput proxy, not validation of the
SmallNet match workload; repeat a matched contention check for final
equal-time claims. The inherited D30 export tool is for QREL only until
its opponent naming is generalized. Live rating is descriptive Game
Rating, not Elo. combined.json uses opponent-specific naming for Forge.
Original review summary retains legacy field names. No new native engine
or Windows smoke run has been performed in this integration.

Next step: use this shared pipeline for new SANI native challengers, not
duplicate existing tournament infrastructure.
