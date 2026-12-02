# ENTROPY-TIME: two-position admission
One unchanged Gen V entropy time policy without QREL ordering; baseline and trace twin.
The two positions in referee_positions.json are transcribed from the user-recovered E025 and F003 referee records, with complete available root/history and original file SHA-256 identities. E025 has three qualified forced D30 values; black-attack has two pre-cap unbounded D30 reports and one unconfirmed node-cap report. No new referee search. Neither position is representative of overall chess strength.

Build three binaries using build_entropy.py --build. Existing validated binaries from efdcf7e can be reused if their patch identities match. Admission checks replay and candidate legality, then runs 18 sequential single-CPU searches: 2 positions x 3 binaries x 3 limits (200k nodes, 10+0.1 and 1+0.1 clocks). Results are saved atomically after each search, and comparison records distinguish qualified, provisional, unconfirmed and unknown moves. Partial reports survive an interruption; use a new --out filename to rerun (not auto-resume).

```powershell
cd C:\Users\walte\chessprogram\LOBE-OCTET
git fetch origin refs/heads/research/entropy-time-admission:refs/remotes/origin/research/entropy-time-admission
git worktree add --detach ../LOBE-ENTROPY-TIME origin/research/entropy-time-admission
cd ../LOBE-ENTROPY-TIME
py -3 -u engines/quantum/entropy_time/check_patches.py
py -3 -u engines/quantum/entropy_time/build_entropy.py --build
py -3 -u engines/quantum/entropy_time/admission.py --cpu 0 --run
```

If the worktree already exists, enter it and use git switch --detach origin/research/entropy-time-admission after fetching. If its three prior binaries have already been validated, skip the build; admission checks the stored patch hashes. If an old incomplete build exists, use a fresh --out directory for build_entropy.py and pass it to admission.py --builds.

Report: LOBE-Arena/entropy-time-two-position-admission.json. No matches or new D30 run. Windows native compilation and engine execution remain pending.
