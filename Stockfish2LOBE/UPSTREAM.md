# Upstream provenance

- Stockfish: https://github.com/official-stockfish/Stockfish
- Exact revision: `edb0d9db6731067ec50ce619ff372b463bc4dd5d`
- Existing upstream control: `research/engine/upstream/stockfish` (unchanged gitlink on main)
- Intended editable copy: `Stockfish2LOBE/engine/`
- Source import status: **pending**. GitHub rejected cross-repository tree reuse and the connector capped bulk blob operations. The reproducible local importer is available in [tools](tools/README.md); it verifies every blob against the pinned commit and does not overwrite an existing mirror.
- NNUE files, compiler, architecture, executable SHA-256, bench signature: not yet verified.
- S000 baseline uses upstream source and original NNUE; no performance or parity claims until measured.
- Preserve upstream AUTHORS, Copying.txt and file-level notices. See licenses/README.md.
