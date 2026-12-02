# Forge — direct PowerShell workflow

Run the existing Python runners directly from the original LOBE checkout. No batch launchers, new worktree, model rebuild, or new opening cohort is required. Stop active jobs and let them exit before updating or switching code. Do not delete existing locks or experiment data.

## Gameplay (first)

Preview and validate the original frozen study without starting games:

```powershell
py -3 -u research/engine/experiments/N004/run_forge_tournament.py --resume-only --workers 6 --resume-scheduler-upgrade
```

After the preview succeeds, resume:

```powershell
py -3 -u research/engine/experiments/N004/run_forge_tournament.py --run --resume-only --workers 6 --resume-scheduler-upgrade --resume-stop
```

The runner requires an existing frozen plan, retains accepted pairs and clears its own STOP only under the Arena lock. Existing failed pair attempts require inspection before an explicit retry. Six game slots; no automatic review.

## Offline review (separate, after gameplay exits)

```powershell
py -3 -u research/engine/game_review/review_forge.py --review-per-variant 4
py -3 -u research/engine/game_review/review_forge.py --run --workers 6 --batch-seconds 240 --review-per-variant 4 --resume-dashboard-upgrade --resume-stop
```

The first command is a preview; the second explicitly starts the review. The cap counts prior starts, six workers refill independently, and the frozen referee and NNUE hashes must match. Both workflows retain the original sibling LOBE-Arena study and review directories. Preserve existing local binaries, upstream checkout, NNUE and LobbyChess dependencies.

## Provenance

Restores the direct PowerShell workflow from research/sani-arena commit 3d41e57c8672ebe5525e002c849c42873b8b7e0a, retaining the consolidated research on main. Windows execution with the original local assets still needs verification. No force-reset or history rewrite.
