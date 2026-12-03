"""Preregistered H4B5 selection and cost accounting; no engine changes."""
import hashlib
import json
import zipfile
from collections import Counter

ENGINE_SOURCE="922bbe7f71765180e4d1271345c9311cb4dc7bcf"
PILOT_SHA="4085e43c059592dca0b6d11e56b17e33371c2dfaed15e4ca094376227bf9a1b9"
CORPUS_SHA="e961b15a9f5eaec557b8609a37999df6fa28349f68df4a56e8e2d11be4d33575"
REFEREE_ORIGINAL="8f46363832337499757de9a64d0d1c74ccab7dd0a97680a1c896ba74637c6854"
REFEREE_PILOT="e0bf17f42d1cba23c17b514c27dff36bc5303174e149facf1774d769828ee63a"
SELECTORS=("GAP","RANDOM","MemoryGap")
ACTIONS={"OBS":(0,100),"C100":(4,100)}
SEED=19085
PROTOCOL=dict(schema="h4b5-preregistered-v1",engine_source=ENGINE_SOURCE,pilot_sha256=PILOT_SHA,
    corpus_manifest_sha256=CORPUS_SHA,families=48,budget=100000,threads=1,hash_mib=32,
    selectors=list(SELECTORS),primary="GAP",gap_max=32,random_seed=SEED,
    random_hierarchy=["same_source_and_budget_band","all_eligible"],budget_band_percent=20,
    random_same_event_allowed=True,random_no_gap="all_eligible",action_mask=4,strength=100,
    max_interventions=1,max_root_searches=384,referee_review_tasks=24,
    referee_engine_preference=[REFEREE_ORIGINAL,REFEREE_PILOT],checkpoints=[26,28,30],
    max_gap_drift_cp=15,material_cp=25,major_cp=75,unresolved_penalty_cp=-75,
    min_mean_cp=2,min_improvements=3,max_regressions=1,max_major_regressions=0,min_ratio=2,
    min_gap_advantage_cp=1,min_paired_material_families=2,bootstrap_samples=10000,bootstrap_seed=19086,
    lean_median_overhead_percent=3,lean_p95_overhead_percent=10,
    timing_note="Single-worker wall time including process startup and logging; diagnostic cost, not CPU-cycle or equal-time proof.")

def require(ok,msg):
    if not ok:raise ValueError(msg)

def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()

def sha(raw):return hashlib.sha256(raw).hexdigest()

def load_population(folder,pilot_archive,manifest,old_pilot):
    require(sha(pilot_archive.read_bytes())==PILOT_SHA,"Wrong pilot archive")
    with zipfile.ZipFile(pilot_archive) as z:
        require(z.testzip() is None,"Pilot CRC")
        pm=json.loads(z.read("manifest.json"));raw=z.read("corpus-manifest.json")
        require(pm["status"]=="completed" and pm["source"]==ENGINE_SOURCE and pm["holdout_searches"]==0
                and sha(raw)==CORPUS_SHA==pm["corpus_manifest_sha256"]
                and raw==(folder/"manifest.json").read_bytes() and json.loads(raw)==manifest
                and sha(z.read("positions.jsonl"))==pm["pilot_sha256"]==manifest["partitions"]["pilot"]["sha256"]
                and z.read("positions.jsonl")== (folder/"pilot.jsonl").read_bytes(),"Frozen corpus/pilot identity")
    dev=[json.loads(x) for x in (folder/"development.jsonl").read_bytes().splitlines()]
    used={r["id"] for r in old_pilot};rows=[r for r in dev if r["id"] not in used]
    require(len(used)==24 and len(rows)==len({r["family"] for r in rows})==48
            and Counter(r["group"] for r in rows)=={f"ply-{s}":12 for s in (40,41,60,61)}
            and all(r["partition"]=="development" for r in rows),"Remaining development quota")
    return rows

def eligible(row):
    return bool(row["certificate"] and row["certificate"]["status"]==1
        and any(o["table"]==3 and o["before"]!=o["after"] for o in row["plan"]))

def gap(row):return row["event"]["alpha"]-row["event"]["original"]

def select(rows,pid,budget):
    pool=[r for r in rows if eligible(r)]
    require(budget==PROTOCOL["budget"],"Frozen budget")
    require(all(gap(r)>=0 for r in pool),"Negative admitted gap")
    g=next((r for r in pool if gap(r)<=32),None)
    m=next((r for r in pool if gap(r)<=32 and r["event"]["support"]>0),None)
    def ordinal(r):return None if r is None else r["event"]["ordinal"]
    def band(r):return 5*r["event"]["end"]//budget
    def rank(r):return sha(f'{SEED}:{pid}:{budget}:{ordinal(r)}'.encode())
    if g is None:
        matched=pool;kind="random_only" if pool else "none"
    else:
        matched=[r for r in pool if r["updated"]["path"]==g["updated"]["path"] and band(r)==band(g)]
        kind="source_band" if len(matched)>1 else "same_only"
        # GAP itself always belongs to the matched pool. A same-only root
        # has no independent matched comparator; do not force a mismatch.
        if not matched:matched=pool;kind="unmatched"
    c=min(matched,key=rank) if matched else None
    return dict(GAP=ordinal(g),RANDOM=ordinal(c),MemoryGap=ordinal(m),match=kind,
                matched_pool=len(matched),eligible_count=len(pool),random_same_event=bool(g is not None and c is g),
                costs={s:costs(rows if s=="RANDOM" or chosen is None else rows[:ordinal(chosen)])
                       for s,chosen in zip(SELECTORS,(g,c,m))})

def costs(rows):
    cert=[r for r in rows if r["certificate"] is not None]
    return dict(trials=len(rows),certificate_attempts=len(cert),certificate_failures=sum(r["certificate"]["status"]!=1 for r in cert),
        empty_plans=sum(r["certificate"]["status"]==1 and not r["plan"] for r in cert),
        nonactionable_certificates=sum(r["certificate"]["status"]==1 and not eligible(r) for r in cert),
        actionable=sum(eligible(r) for r in cert),probes=sum(r["updated"]["probes"] for r in cert),
        temporary_moves=sum(r["updated"]["moves"] for r in cert),plan_operations=sum(len(r["plan"]) for r in cert),
        captured_child_nodes=sum(r["original"]["nodes"] for r in rows))

