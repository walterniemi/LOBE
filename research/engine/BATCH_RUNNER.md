# Dedicated research console

PowerShell entry point (defaults to all remaining N003 roots):

    & .\research\engine\RUN_LAB.ps1

Optional: `-Roots 25` for up to 25 new roots or `-NormalPriority` for idle-machine timing. The entry point checks the existing Python environment and forwards the exit code; it never installs packages or pulls code. If local script execution policy prevents running the entry point, use the Python command below instead.

From the LOBE repository root, after one-time N003 input freezing and a successful pilot:

    py -3 -u research/engine/run_batch.py n003 --roots 100

No menu, repeated confirmation, training, new corpus or automatic Git pull.
Completes up to 100 *remaining* roots using the existing frozen n003-corpus and
n003-study-v2. The scientific manifest, engine settings, per-root atomic
checkpoints and grading protocol are unchanged. A new unique session folder
under sibling LOBE-Arena/runs contains live combined run.log, meta.json,
summary.json and a cumulative N003 ZIP at orderly exit (including ordinary
Python failures). Checkpoints themselves remain in the original study directory
so sessions can resume; the archive is a snapshot, not a second live study.
No per-four-root prompts. STOP is checked between roots, not during a search.
Create an empty file named STOP in the printed session folder from a different
terminal to stop after the current root and write the report and ZIP. A later
invocation uses a new session directory and resumes missing roots. Hard shutdown
may leave stale locks or no final ZIP; inspect processes and checkpoints before
removing stale locks. Never clear a lock while its owner is active.

The runner defaults to Windows below-normal process priority and limits
BLAS/OpenMP environment settings to 1. This does NOT change Stockfish's explicit
UCI threads (N003 audit still 4). It does not guarantee CPU/thermal isolation.
Timed search results can be affected by desktop load. Use normal priority on an
otherwise idle machine for competitive or timing confirmation:
    py -3 -u research/engine/run_batch.py --priority normal n003 --roots 4

Generic noninteractive native executable mode (explicit argument vector):
    py -3 -u research/engine/run_batch.py command --tag smoke --cwd . -- python -c "print('hello')"

Use the literal placeholder {run_dir} in output arguments to place artifacts in
the session directory, or have the child read LOBE_RUN_DIR. No Invoke-Expression,
no shell evaluation. A generic job must explicitly route its outputs; the runner
does not isolate files written to fixed paths or add resume to arbitrary tools.
Generic tools do not automatically support STOP. The shared runner lock covers
this runner's invocations only, not other legacy launchers or custom runs.
Do not start another engine experiment or update the research checkout during
a run. Work in the other repository or another checkout if needed. The wrapper
records the starting Git revision, not a copy of uncommitted sources. A run's
exit code is propagated; inspect summary.json and the N003 archive's
run-status.json for the completed-root count. No silent automatic retries.

Tests:
    py -3 -m unittest discover -s research/engine -p test_run_batch.py

Windows end-to-end engine execution requires local validation.
