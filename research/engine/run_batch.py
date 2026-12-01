"""Run a bounded LOBE research job with a unique session directory and live log."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
ENGINE = ROOT / 'research/engine'
ARENA = ROOT.parent / 'LOBE-Arena'


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def make_run_dir(base, tag):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}', tag):
        raise ValueError('Tag must be 1-64 letters, digits, underscores or hyphens')
    base = base.resolve()
    base.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
    return Path(tempfile.mkdtemp(prefix=f'{stamp}_{tag}_', dir=base))


def settings(run_dir):
    env = os.environ.copy()
    env.update(OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1',
               PYTHONUNBUFFERED='1', PYTHONIOENCODING='utf-8', LOBE_RUN_DIR=str(run_dir))
    return env


def git_head():
    try:
        return subprocess.check_output(['git','rev-parse','HEAD'], cwd=ROOT,
                                       text=True, stderr=subprocess.DEVNULL).strip()
    except (OSError, subprocess.SubprocessError):
        return None


def execute(command, cwd, run_dir, priority):
    env = settings(run_dir)
    flags = 0
    if os.name == 'nt' and priority == 'below-normal':
        flags = subprocess.BELOW_NORMAL_PRIORITY_CLASS
    meta = dict(started_utc=utc_now(), command=command, cwd=str(cwd), run_dir=str(run_dir),
                git_head=git_head(), python=sys.version, requested_priority=priority,
                windows_creation_flags=flags,
                environment={k:env[k] for k in ('OMP_NUM_THREADS','MKL_NUM_THREADS',
                            'OPENBLAS_NUM_THREADS','PYTHONUNBUFFERED','LOBE_RUN_DIR')})
    (run_dir/'meta.json').write_text(json.dumps(meta,indent=2)+'\n',encoding='utf-8')
    code=1
    status='error'
    try:
        with (run_dir/'run.log').open('x',encoding='utf-8',buffering=1) as log:
            def emit(line):
                log.write(line)
                print(line,end='',flush=True)
            emit(f'Run directory: {run_dir}\n')
            emit(f'Command: {subprocess.list2cmdline(command)}\n')
            with subprocess.Popen(command,cwd=cwd,env=env,stdin=subprocess.DEVNULL,
                                  stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                                  text=True,encoding='utf-8',errors='replace',
                                  bufsize=1,creationflags=flags) as child:
                try:
                    for line in child.stdout:
                        emit(line)
                    code=child.wait()
                    status='ok' if code==0 else 'failed'
                except KeyboardInterrupt:
                    # Ctrl+C also reaches console children on Windows. Prefer STOP for N003.
                    (run_dir/'STOP').touch()
                    emit('\nInterrupted; waiting for child shutdown.\n')
                    for line in child.stdout:
                        emit(line)
                    code=child.wait()
                    status='interrupted'
                    if code==0:
                        code=130
    except BaseException as exc:
        meta['error']=repr(exc)
        raise
    finally:
        summary=dict(meta,finished_utc=utc_now(),exit_code=code,status=status,
                     stop_requested=(run_dir/'STOP').exists())
        (run_dir/'summary.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
        print(f'Run status: {status}; exit code {code}; logs: {run_dir}',flush=True)
    return code


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--runs',type=Path,default=ARENA/'runs')
    p.add_argument('--priority',choices=('normal','below-normal'),default='below-normal')
    sub=p.add_subparsers(dest='mode',required=True)
    n=sub.add_parser('n003',help='Resume frozen N003; no prompts, training or fresh corpus')
    n.add_argument('--roots',type=int,default=100,choices=range(1,101),metavar='1-100')
    c=sub.add_parser('command',help='Run an explicit executable and argument vector (no shell)')
    c.add_argument('--tag',required=True)
    c.add_argument('--cwd',type=Path,default=ARENA)
    c.add_argument('argv',nargs=argparse.REMAINDER)
    a=p.parse_args()
    cwd=ROOT if a.mode=='n003' else a.cwd.resolve(strict=True)
    tag='n003-calib' if a.mode=='n003' else a.tag
    argv=[] if a.mode=='n003' else a.argv
    if argv and argv[0]=='--':
        argv=argv[1:]
    if a.mode=='command' and not argv:
        p.error('Supply an executable and arguments after --')
    # Only this runner's jobs share this lock; legacy tools may not honor it.
    base=a.runs.resolve()
    base.mkdir(parents=True,exist_ok=True)
    lock=base/'.active.lock'
    try:
        lock.mkdir()
    except FileExistsError:
        p.error(f'Another runner may be active: {lock}. Never clear an active lock.')
    try:
        run_dir=make_run_dir(base,tag)
        (lock/'owner.json').write_text(json.dumps(dict(pid=os.getpid(),run_dir=str(run_dir))),encoding='utf-8')
        if a.mode=='n003':
            argv=[sys.executable,'-u',str(ENGINE/'experiments/N003/run_n003.py'),
                  '--batch',str(a.roots),'--non-interactive','--archive-dir',str(run_dir),
                  '--stop-file',str(run_dir/'STOP')]
            print(f'Graceful stop: create an empty file at {run_dir / "STOP"}',flush=True)
        else:
            argv=[s.replace('{run_dir}',str(run_dir)) for s in argv]
        return execute(argv,cwd,run_dir,a.priority)
    finally:
        owner=lock/'owner.json'
        if owner.exists():
            owner.unlink()
        lock.rmdir()


if __name__=='__main__':
    sys.exit(main())
