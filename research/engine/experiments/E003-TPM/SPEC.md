# E003-TPM — Threat Persistence Memory
Status: planned, no code or results.

Retain previously identified opponent reply keyed to the exact position within one search; when a completed score improves sharply and reply vanishes, increase its ordering priority. Compare 75/150/250 UCI-cp triggers (convert to internal units correctly). Bound storage, validate legality, never treat old score as proof. Inspect existing TT/history first. Measure stable discovery, regret and overhead.

Controls and acceptance: ../../EXPERIMENT_PROTOCOL.md. Record patch/build/metrics; independent audit before integration.

E013 (decaying threat persistence) is an optional variant within E003. Compare it against a single remembered reply first. Record position key, move, age, depth and bound. Use memory only to prioritize a new search.
