# QUINTET screen on a Linode G7 Dedicated 96x48 (Ubuntu 24.04)

The same frozen screen as on Windows: five SF20 arms versus S020, 700 opening pairs each (7,000 games),
100K nodes per move, 1 thread and 32 MB hash per engine, competition rules. At fixed nodes the machine
changes only speed, never a game. The cloud engines must reproduce the bench node counts of the locally
verified Windows build exactly, and `setup.sh` stops if they don't.

## Settings

| Setting | Value | Why |
|---|---|---|
| Game workers | **36** (`WORKERS=36`) | One Python process drives all games. Measured 2026-12-04: about 1.6 ms of runner CPU per move on a fast core, roughly 3–3.5 ms on Zen 3, so the runner saturates at about 28–40 concurrent games. More workers add nothing. Results don't depend on this number, and it may be changed on resume. |
| Build | `ARCH=native`, `-j 48`, Ubuntu's g++ | Stockfish picks the best instruction set the CPU has (AVX-512/VNNI if present), better than a fixed avx2/bmi2. Behaviour is architecture-independent: the 16 bench counts must match the local build. |
| Audit | 128 positions, 24 workers | Required by the runner for this exact build. A few minutes. |
| Memory | about 92 engine processes × ~200 MB ≈ 18 GB | Well inside 96 GB. |
| Files | `ulimit -n 65536` in the arena window | Two engine pipes per game. |
| Persistence | tmux session `lobe` | SSH drops don't stop the games. |
| Everything | under `/root/lobe` | One folder to package and copy back. |

**Check after the pilot.** Run `top`. If the `python` process sits near 100%, the runner, not the CPUs, is the limit. That's still valid, just slower; a lower `WORKERS` changes nothing. The scoreboard shows the pace.

## Status (2026-12-04)

- **On hold:** waiting on a Linode support ticket. The screen is running locally meanwhile.
- **SSH key:** `C:\Users\walte\.ssh\id_ed25519` (label `lobe-linode`), already added to Linode.
- **Plan choice:** G8 Dedicated 96x48 ($1.62/hr, 5th-gen EPYC) if Seattle offers it, else G7 96x48 ($1.56/hr). Not G7 256x56 ($4.15/hr): it's mostly unused RAM.
- **Before uploading:** re-run `Make-CloudBundle.ps1` so the bundle carries the latest code.
- **If the local screen is partly done:** a cloud run must start its own new output folder; its build differs, so the two can't be merged.

## Steps

**On Windows (PowerShell):**
```powershell
cd C:\Users\walte\chessprogram\LOBE20-QUINTET\research\engine\experiments\LOBE20-QUINTET\cloud
.\Make-CloudBundle.ps1
scp C:\Users\walte\chessprogram\LOBE-Arena\lobe20-cloud-bundle.tar.gz root@<IP>:/root/
```

**On the box (`ssh root@<IP>`):**
```bash
tar -xzf lobe20-cloud-bundle.tar.gz          # creates /root/lobe
bash lobe/code/cloud/setup.sh                 # packages, source, network, 16 builds, identity, audit
SMOKE=1 bash lobe/code/cloud/run.sh           # one game
bash lobe/code/cloud/run.sh                   # the screen, in tmux
tmux attach -t lobe                           # watch; Ctrl-b n switches window, Ctrl-b d detaches
```

**Pause and resume:**
- Pause: `touch /root/lobe/lobe20-quintet-100k-v1/STOP`. Running games finish and nothing is lost.
- Resume: `rm /root/lobe/lobe20-quintet-100k-v1/STOP`, `tmux kill-session -t lobe`, then `bash lobe/code/cloud/run.sh`.

**When the arena window reports it has finished:**
```bash
bash lobe/code/cloud/package.sh               # one .tar.gz + .sha256 in /root/lobe
```

**Back on Windows:**
```powershell
scp "root@<IP>:/root/lobe/lobe20-quintet-cloud-results-*" C:\Users\walte\chessprogram\LOBE-Arena\
Get-FileHash C:\Users\walte\chessprogram\LOBE-Arena\lobe20-quintet-cloud-results-*.tar.gz   # compare with the .sha256
mkdir C:\Users\walte\chessprogram\LOBE-Arena\lobe20-cloud; tar -xzf <package> -C C:\Users\walte\chessprogram\LOBE-Arena\lobe20-cloud
```

Then **delete the Linode.** It keeps billing while it exists, even when powered off.

**Notes:**
- Results go to `LOBE-Arena`, not into the git repository. That's about 1 GB of games, and it keeps them with all earlier runs.
- Use SSH-key login. Password login for root can be disabled for the few hours the box exists.
