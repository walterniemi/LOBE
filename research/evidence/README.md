# Private evidence archive — 2026-12-01

This is an inventory of the 33 result files available in the conversation
runtime, NOT an exhaustive copy of all user-local runs. Twelve ZIP files
passed CRC; all JSON and JSONL files parsed. Fingerprints identify the raw
uploaded bytes, including partial and cumulative snapshots. Do not treat
multiple cumulative snapshots as independent experiments.

The original-byte packet LOBE-evidence-20261201.zip is delivered separately.
It is 8,343,430 bytes (15,558,863 original bytes) and has SHA-256:
4be022098128492bc47a32d04d4817f358abc830118b295004cda240f2cdb637

Inventory and importer committed here; original files are not yet uploaded.
From the user's existing LOBE checkout, use a new worktree:

    git fetch origin research/evidence-archive
    git worktree add -b research/evidence-archive ../LOBE-EVIDENCE origin/research/evidence-archive
    cd ../LOBE-EVIDENCE
    python research/evidence/import_packet.py "C:/path/to/LOBE-evidence-20261201.zip" --import-files
    git status
    git add research/evidence/2026-12-01/files
    git commit -m "Archive verified original research result files"
    git push origin research/evidence-archive

No changes to main, neural, native, or draft branches. No engine runs.
Do not force-push. Verify repository privacy before uploading.
