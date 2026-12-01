# QUANTUM match-to-referee pilot

Run from the OCTET checkout on Windows. No manual PGN creation.

Prerequisites: existing validated QIMO (+256), QIMO-D (zero interaction), frozen Stockfish19 and both NNUE files. Prepare the same five-entry asset JSON documented in [oct008.py](oct008.py); paths refer to existing local binaries, not imaginary default builds. The known book and Fastchess defaults match E020. Use `--book` and `--fastchess` if stored elsewhere. Historical E001 and Magnitude PGNs must exist. Supply other old PGNs via repeated `--exclude-pgn`. Exact-root exclusion is not opening-family independence. Keep the machine idle; do not run competing engine jobs. Do not use a generic wrapper that already holds the shared Arena lock.

Preview:

```powershell
py -3 -u engines/quantum/run_quantum.py --assets assets.json
```

Run (repeat unchanged until match and forensic batches finish):

```powershell
py -3 -u engines/quantum/run_quantum.py --assets assets.json --run
```

Defaults: five opening pairs (10 games), 10+0.1, two concurrent games, one thread each, hash 32 MiB, same frozen networks. One pair per invocation, 300s match watchdog, no score adjudication. Only normal board-supported results accepted; time forfeits or abnormal outcomes remain in raw evidence and block automatic advancement. The full frozen cohort then feeds OCT-008 paired mode, 500M nominal total node admission budget, up to four searches per invocation. Node overshoots charged; no hard guarantee on engine search time. No automatic retries; inspect evidence before retrying with the explicit flag. All matches are against stock Stockfish; additive is only a same-root forensic control.

For a two-game pilot specify `--pairs 1 --out ../LOBE-Arena/quantum-match-pilot` and keep both options on every repeat. For a larger screen choose up to 20 pairs before freezing. Five pairs are exploratory, not an Elo confirmation. Changing source/assets/settings requires a new output. Actual PGN origin, native patch identity and build parity must be independently certified by the operator. No builds or searches were executed when implementing this launcher.
