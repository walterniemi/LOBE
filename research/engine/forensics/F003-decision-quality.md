# F003 decision-quality follow-up

Use grade_search_metrics.py on the completed screen. No diagnostic searches repeated. The uploaded completed F003 screen has 40 A/F pairs, 10 position IDs and 17 distinct position-move choices; nominal forced search cap is 34 million nodes at 2M each. Only the frozen A binary matching the archived SHA-256 is accepted. Full archived move histories, one thread, 32 MiB hash and fresh game token per forced search. Each selected move is graded once per position, reused across budgets.

PowerShell from LOBE root:

    python research/engine/forensics/test_grade_search_metrics.py
    python research/engine/forensics/grade_search_metrics.py `
      --screen research/engine/results/f003-budget-screen.jsonl `
      --referee ../LOBE-Arena/stockfish-e000.exe `
      --nodes 2000000 `
      --out research/engine/results/f003-decision-quality.jsonl

Report F-minus-A centipawn differences only when both scores are exact (same move gives zero by identity). Strictly separated reported bounds support direction but not an exact magnitude. Overlapping/touching bounds, missing scores and distinct moves with mate scores remain unresolved. Exact equal scores are not proof of equal game-theoretic value. The final UCI score may be from an earlier completed iteration; score_nodes and actual nodes are recorded. A node budget is a cap, not guaranteed utilization. Referee estimates are search-dependent, not ground truth. No unrestricted reference search: this is relative decision quality, not absolute regret against an optimal move. No automatic 10M escalation.

Save source and referee hashes, full trajectories, grades, original telemetry differences and summaries per budget. Reused grades across budgets are correlated; no event-level p-values or Elo inference. Output file is exclusive-create and flushed after each grade. No changes to engine or weights. Unit tests included; execution on user's laptop required (no native engine execution in this change).
