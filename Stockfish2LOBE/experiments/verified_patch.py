"""Isolated Git patch application with content and reverse-roundtrip checks."""
import hashlib
import os
from pathlib import Path
import re
import subprocess


def digest(data):
    return hashlib.sha256(data).hexdigest()


def isolated_git(work, args, log, timeout):
    # Inherited Git variables can override even an explicit working directory.
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith('GIT_')}
    # Use the OS working directory, not a Windows path argument to MSYS Git.
    cmd = ['git', '-c', 'core.autocrlf=false', *args]
    r = subprocess.run(cmd, cwd=work, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       timeout=timeout, check=False)
    log.write_bytes(r.stdout)
    if r.returncode or b'skipped patch' in r.stdout.lower():
        raise RuntimeError(f'Git patch gate failed: {log}')
    return r.stdout


def init_isolated(work, logs, arm, timeout):
    isolated_git(work, ['init', '-q'], logs / (arm + '-git-init.log'), timeout)
    # MSYS Git can report /c/Users/... while Python uses C:\\Users\\...
    # Record the absolute path for diagnosis, but validate using relative
    # Git invariants that do not depend on the runtime's path syntax.
    top = isolated_git(work, ['rev-parse', '--show-toplevel'],
                       logs / (arm + '-git-root.log'), timeout)
    gitdir = isolated_git(work, ['rev-parse', '--git-dir'],
                          logs / (arm + '-git-dir.log'), timeout)
    prefix = isolated_git(work, ['rev-parse', '--show-prefix'],
                          logs / (arm + '-git-prefix.log'), timeout)
    inside = isolated_git(work, ['rev-parse', '--is-inside-work-tree'],
                          logs / (arm + '-git-inside.log'), timeout)
    if (not (work / '.git').is_dir() or gitdir.strip() != b'.git'
            or prefix.strip() or inside.strip() != b'true'):
        raise RuntimeError(f'Git worktree root mismatch: {work}; '
                           f'top={top!r}, gitdir={gitdir!r}, prefix={prefix!r}, inside={inside!r}')
    print(f'GIT ROOT VERIFIED {arm}: {os.fsdecode(top).strip()}', flush=True)


def tree_hashes(work, prefix):
    return {p.relative_to(work).as_posix(): digest(p.read_bytes())
            for p in (work / prefix).rglob('*') if p.is_file()}


def apply_verified(work, prefix, patch_copy, logs, arm, timeout):
    raw = patch_copy.read_bytes()
    targets = re.findall(rb'^diff --git a/([^\r\n ]+) b/([^\r\n ]+)$', raw, re.M)
    paths = [b.decode('utf-8') for a, b in targets if a == b]
    if (not paths or len(paths) != len(targets) or len(set(paths)) != len(paths)
            or any(not p.startswith(prefix + '/') or '..' in Path(p).parts for p in paths)):
        raise RuntimeError('Unexpected patch path set: ' + str(patch_copy))
    before = tree_hashes(work, prefix)
    def apply(label, *args):
        if patch_copy.parent.resolve() != work.resolve():
            raise RuntimeError('Patch must reside in the isolated worktree root')
        isolated_git(work, ['--git-dir=.git', '--work-tree=.', 'apply', '--verbose',
                            *args, patch_copy.name],
                     logs / (arm + '-patch-' + label + '.log'), timeout)
    apply('check', '--check')
    apply('apply')
    after = tree_hashes(work, prefix)
    changed = {p for p in before.keys() | after.keys() if before.get(p) != after.get(p)}
    if changed != set(paths):
        raise RuntimeError(f'Patch target mismatch {arm}: expected {paths}, changed {sorted(changed)}')
    apply('reverse-check', '--reverse', '--check')
    apply('reverse', '--reverse')
    if tree_hashes(work, prefix) != before:
        raise RuntimeError('Reverse patch failed byte-for-byte restoration: ' + arm)
    apply('reapply')
    if tree_hashes(work, prefix) != after:
        raise RuntimeError('Reapply failed byte-for-byte reproduction: ' + arm)
    result = {'roundtrip_verified': True, 'targets': {p: {'before': before.get(p), 'after': after.get(p)}
                                                       for p in sorted(paths)}}
    for p, row in result['targets'].items():
        print(f'PATCH VERIFIED {arm} {p}: {str(row["before"])[:12]} -> {str(row["after"])[:12]}', flush=True)
    return result


def verify_after_build(work, evidence):
    for p, row in evidence['targets'].items():
        f = work / p
        actual = digest(f.read_bytes()) if f.is_file() else None
        if actual != row['after']:
            raise RuntimeError('Patched source changed during compilation: ' + p)

def bench_signature(log):
    raw = log.read_text(encoding='utf-8', errors='replace')
    rows = []
    for line in raw.splitlines():
        if re.match(r'^Position:\s+\d+/\d+', line):
            rows.append({'position': line.strip(), 'infos': [], 'bestmoves': []})
        elif rows and line.startswith('info depth ') and ' score ' in line:
            rows[-1]['infos'].append(' '.join(re.sub(r'\b(?:time|nps|hashfull)\s+\d+', '', line).split()))
        elif rows and line.startswith('bestmove '):
            rows[-1]['bestmoves'].append(line.strip())
    totals = re.findall(r'^Nodes searched\s*:\s*(\d+)\s*$', raw, re.M)
    if len(totals) != 1 or not rows or any(not r['infos'] or len(r['bestmoves']) != 1 for r in rows):
        raise RuntimeError('Incomplete bench signature: ' + str(log))
    return int(totals[0]), rows


def search_gate(out, manifest, logs, arms, run, timeout):
    report = {}
    control = None
    for arm in arms:
        exe = out / manifest['builds'][arm]['executable']
        log = logs / (arm + '-direct-N100K.log')
        run([str(exe), 'bench', '32', '1', '100000', 'default', 'nodes'],
            exe.parent, log, timeout)
        nodes, rows = bench_signature(log)
        row = {'nodes': nodes, 'positions': len(rows), 'log_sha256': digest(log.read_bytes())}
        if control is None:
            control = (nodes, rows)
        else:
            cn, cr = control
            if [r['position'] for r in rows] != [r['position'] for r in cr]:
                raise RuntimeError('Bench cohort mismatch: ' + arm)
            row['different_positions'] = sum(a != b for a, b in zip(rows, cr))
            row['bestmove_ponder_differences'] = sum(a['bestmoves'] != b['bestmoves'] for a, b in zip(rows, cr))
            row['identical'] = (nodes, rows) == control
            print(f'DIRECT BENCH {arm}: {row["different_positions"]}/{len(rows)} changed search traces; '
                  f'{row["bestmove_ponder_differences"]} changed bestmove/ponder; {nodes:,} nodes', flush=True)
            if row['identical']:
                print('WARNING: no observed search differentiation; mechanism activation remains unproven.', flush=True)
        report[arm] = row
    return report
