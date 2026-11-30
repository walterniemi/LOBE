# CF001 — Threat rediscovery (discovery only)
E001 Round 3: Black E000 played 28...Qg6 (-106, depth17, 130ms); White played 29.d7 (+286); Black next reported -446. Diagnostic FEN: r3r1k1/5ppp/p2P3q/8/p2Q4/P7/1P1R2PP/2K4R b - - 0 28. Full history not used in the original manual diagnostic.

- 1M nodes MultiPV3: Qg6 -113, Re2 -121, Rad8 -165 at completed depth18.
- 10M nodes MultiPV3: Re2 -120, Rad8 -188, Re6 -239 at completed depth26; Qg6 drops out of reported top 3 at depth20 (~2.39M nodes).
- After Qg6, independent White-root search: d7 +443, Rd3 +134, Qd3 +56 at depth24; final d7 +452.
- Forced Qg6, MultiPV1: -453 at completed depth25; forced Re2 -99 at completed depth29, depth30 -97 lowerbound. 354 cp reference difference at matched nominal 10M-node limits; different achieved depths.
- Forced Qg6 PV: d7 at depth3 (95 nodes, -853), depth11 -426; depth12 b3 +9 (3357 nodes); depth20 Rd3 -110 (1091772 nodes); depth21 d7 -430 (1534317 nodes); depth25 d7 -453.

Observed: PV and scores change across iterations. Supports inferior Qg6 under deeper reference search, not proof of a pruning bug or novel memory failure. No internal traces. Unrestricted MultiPV1 at short budgets still pending. Reproduce with full PGN history, log d7 ordering, reduction, pruning/bounds and TT interactions in diagnostic build. Test other positions before tuning. Do not hard-code d7 or this FEN.

Raw logs: [1M](CF001/01-multipv-1m.txt), [10M](CF001/02-multipv-10m.txt), [forced](CF001/03-forced-10m.txt).
