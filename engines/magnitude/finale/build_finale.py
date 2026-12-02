"""One frozen Relay-Bastion championship entrant. Reuse existing native build/smoke infrastructure only."""
import argparse
import importlib.util
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
R=ROOT/'research/engine'
ARENA=ROOT.parent/'LOBE-Arena'
HELPER=ROOT/'engines/quantum/generation2/build_generation2.py'
spec=importlib.util.spec_from_file_location('native_build_helper',HELPER)
B=importlib.util.module_from_spec(spec)
spec.loader.exec_module(B)
B.HERE=HERE
B.CONFIG=json.loads((HERE/'variants.json').read_text(encoding='utf-8'))
B.VARIANTS=tuple(v['id'] for v in B.CONFIG['variants'])
B.ALL=B.VARIANTS
B.DEFAULT_BUILD=ARENA/'relay-bastion-finale-build'

def preflight():
    if B.CONFIG['upstream']!=B.PIN or B.VARIANTS!=('RELAY-BASTION',):
        raise ValueError('Wrong roster')
    header=(HERE/'qimo.h').read_text(encoding='utf-8')
    for v in B.CONFIG['variants']:
        patch=(HERE/v['patch']).read_text(encoding='utf-8')
        body=patch.split('diff --git a/src/qimo.h b/src/qimo.h\n',1)[1]
        extracted='\n'.join(l[1:] for l in body.splitlines() if l.startswith('+') and not l.startswith('+++'))+'\n'
        if extracted!=header:
            raise ValueError('Patch/header parity: '+v['id'])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--upstream',type=Path,default=ROOT.parent/'LOBE/research/engine/upstream/stockfish')
    p.add_argument('--nnue',type=Path)
    p.add_argument('--bash',type=Path,default=Path(r'C:\msys64\usr\bin\bash.exe'))
    p.add_argument('--out',type=Path,default=ARENA/'relay-bastion-finale-build')
    p.add_argument('--only',choices=B.ALL,help='Build the championship entrant')
    p.add_argument('--build',action='store_true')
    a=p.parse_args()
    preflight()
    if sys.platform!='win32':
        p.error('Windows UCRT64 build workflow')
    upstream=a.upstream.resolve(strict=True)
    net=(a.nnue or upstream/'src'/B.NET_NAME).resolve(strict=True)
    bash=a.bash.resolve(strict=True)
    folder=a.out.resolve()
    B.outside(folder,ROOT)
    B.outside(folder,upstream)
    if Path(B.git(upstream,'rev-parse','--show-toplevel').decode().strip()).resolve()!=upstream:
        raise ValueError('Not an initialized independent Stockfish repository')
    if B.git(upstream,'cat-file','-t',B.PIN).strip()!=b'commit' or B.sha(net)!=B.NET_SHA:
        raise ValueError('Wrong upstream or NNUE')
    head=B.git(ROOT,'rev-parse','HEAD').decode().strip()
    for f in (HERE/'variants.json',HERE/'qimo.h',HERE/'test_policy.cpp',Path(__file__),HELPER):
        if B.git(ROOT,'show',head+':'+f.relative_to(ROOT).as_posix())!=f.read_bytes().replace(b'\r\n',b'\n'):
            raise ValueError('Uncommitted source '+str(f))
    patches={v['id']:B.patch_identity(v,head)[1] for v in B.CONFIG['variants']}
    plan=dict(schema='relay-bastion-finale-build-v1',upstream=B.PIN,source_commit=head,
              upstream_dir=str(upstream),net=str(net),net_sha256=B.NET_SHA,bash=str(bash),
              bash_sha256=B.sha(bash),patches=patches,command='make -j2 build ARCH=native COMP=mingw',
              builder_sha256=B.sha(HELPER),adapter_sha256=B.sha(__file__),registry_sha256=B.sha(HERE/'variants.json'),
              platform=sys.platform)
    print(json.dumps(plan,indent=2),flush=True)
    if not a.build:
        print('Preview only. No compiler, engine, or worktree launched.',flush=True)
        return
    if list((upstream.parent.parent/'results').glob('*.lock')):
        raise RuntimeError('Original LOBE research lock exists; finish that job first')
    with B.lab_lock():
        folder.mkdir(parents=True,exist_ok=True)
        manifest=folder/'build-plan.json'
        if manifest.exists():
            if B.load(manifest)!=plan:
                raise ValueError('Frozen plan differs; use a new output directory')
        else:
            if any(folder.iterdir()):
                raise ValueError('Unplanned nonempty output')
            B.dump(manifest,plan)
        for name in (a.only,) if a.only else B.ALL:
            B.build_one(folder,plan,name)
        if not all((folder/n/'validated.json').is_file() for n in B.ALL):
            print('Partial build; resume with same flags minus --only.',flush=True)
            return
        _,builds=B.verify_builds(folder,plan)
        configs=[dict(name=n,executable=builds[n]['path'],binary_sha256=builds[n]['sha256'],
                      options=dict(EvalFile=str(net),Threads=1,Hash=32,SyzygyProbeLimit=0,UCI_LimitStrength=False))
                 for n in B.ALL]
        B.dump(folder/'engines.json',dict(schema='relay-bastion-finale-roster-v1',plan=plan,engines=configs))
        print('RELAY-BASTION validated; roster: '+str(folder/'engines.json'),flush=True)

if __name__=='__main__':
    main()
