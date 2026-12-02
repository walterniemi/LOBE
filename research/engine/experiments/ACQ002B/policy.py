"""ACQ-002B: fresh cohort, paid cold restart schedules and pair/value accounting."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
import zipfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"ACQ002A"))
from protocol import select as select_a, qualified, nodes, board_key, GROUPS, DEPTHS

A_SHA="7645b9b52ad201d2f3e3c882dc380f73339ec696b87fb63c504ad1cf517e45d3"
SEED="ACQ-002B-v1"
SHORT=10_000_000
LONG=30_000_000
ARMS=("fixed","escalate","hard_first","hard_audit")


def digest(b):
    return sha256(b).hexdigest()


def rank(tag,s):
    return digest((SEED+"/"+tag+"/"+s).encode())


def select(c_archive,a_archive):
    prior,used_a=select_a(c_archive)
    if digest(a_archive.read_bytes())!=A_SHA:
        raise ValueError("Expected exact completed ACQ-002A archive SHA256 "+A_SHA)
    with zipfile.ZipFile(a_archive) as z:
        if z.testzip() or len(z.namelist())!=len(set(z.namelist())):
            raise ValueError("ACQ-002A archive integrity failure")
        plan=json.loads(z.read("acq002a-study-v1/plan.json"))
        if plan["roots"]!=used_a or any(json.loads(z.read(f"acq002a-study-v1/root-{i:02}.json"))["root"]!=r for i,r in enumerate(used_a)):
            raise ValueError("ACQ-002A cohort mismatch")
    with zipfile.ZipFile(c_archive) as z:
        pool=[json.loads(l) for l in z.read("n003c-corpus/roots.jsonl").splitlines() if l.strip()]
    used=prior["roots"]+used_a
    games={r["game"] for r in used}; boards={board_key(r) for r in used}
    fresh=[r for r in pool if r["game"] not in games and board_key(r) not in boards]
    if len(fresh)!=72 or Counter(r["group"] for r in fresh)!=dict.fromkeys(GROUPS,18):
        raise ValueError("Expected 72 unused roots, 18/category")
    buckets={g:sorted((r for r in fresh if r["group"]==g),key=lambda r:rank("cohort",r["game"]+"/"+r["fen"]))[:2] for g in GROUPS}
    rows=[dict(buckets[g][i],source_pool_id=buckets[g][i]["id"],id=f"acq002b-{g}-{i+1:02}") for i in range(2) for g in GROUPS]
    audit=sorted((r["id"] for r in rows),key=lambda k:rank("audit",k))[:2]
    return prior,rows,audit


def value(r,move,depth=30):
    ck=r.get("checkpoints",{}).get(str(depth),{})
    v=ck.get("report") or {}
    if (r.get("move")!=move or ck.get("status")!="cp" or type(v.get("cp")) is not int
            or v.get("depth")!=depth or (v.get("pv") or [None])[0]!=move
            or v.get("mate") is not None or v.get("lowerbound") or v.get("upperbound")):
        return None
    return v["cp"]


def complete(r,move):
    return all(value(r,move,d) is not None for d in DEPTHS)


def harder(moves,cheap):
    # Shallower scored report first; missing depth treated as unknown/hard.
    # Deterministic UCI tie-break; not an estimate calibrated on new outcomes.
    def key(m):
        d=cheap[m].get("depth")
        return (d if type(d) is int and d>=0 else -1,m)
    return sorted(moves,key=key)


def cheap_interval(r,move):
    cp=r.get("cp"); lo=r.get("lowerbound"); hi=r.get("upperbound")
    if (r.get("move")!=move or (r.get("pv") or [None])[0]!=move or r.get("score_reported") is not True
            or type(cp) is not int or r.get("mate") is not None or (lo and hi)):
        return None
    return (None if hi else cp,None if lo else cp)


def separated(moves,cheap):
    a,b=(cheap_interval(cheap[m],m) for m in moves)
    if a is None or b is None: return False
    return ((a[0] is not None and b[1] is not None and a[0]-b[1]>=25)
            or (b[0] is not None and a[1] is not None and b[0]-a[1]>=25))


def execute(arm,moves,cheap,search,*,audit=False,hard_result=None):
    """search(move,cap) is the only source of new observations; no future vault."""
    if arm not in ARMS or len(moves)!=2 or len(set(moves))!=2 or set(cheap)!=set(moves):
        raise ValueError("Invalid two-move policy request")
    order=harder(moves,cheap)
    grades={}; attempts=[]; deferred=[]
    def buy(m,cap):
        r=search(m,cap)
        nodes(r)
        if r.get("move")!=m: raise ValueError("Wrong forced move")
        grades[m]=r
        attempts.append(dict(move=m,cap=cap,report=r))
    if arm=="fixed":
        for m in order: buy(m,LONG)
    elif arm=="escalate":
        for m in order: buy(m,SHORT)
        # Escalation is allowed by prior 1M separation or one complete 10M sibling.
        # Never replace a complete short grade; all restart nodes are paid.
        if separated(moves,cheap) or any(complete(grades[m],m) for m in order):
            for m in order:
                if not complete(grades[m],m): buy(m,LONG)
    elif arm=="hard_first":
        buy(order[0],LONG)
        if complete(grades[order[0]],order[0]): buy(order[1],LONG)
        else: deferred=[order[1]]
    else:
        if hard_result is None: raise ValueError("Audit arm requires nested hard-first record")
        grades=dict(hard_result["grades"]); attempts=list(hard_result["attempts"])
        deferred=list(hard_result["deferred"])
        if audit and deferred:
            buy(deferred[0],LONG); deferred=[]
    return dict(arm=arm,order=order,grades=grades,attempts=attempts,deferred=deferred,
                audit_assigned=bool(audit) if arm=="hard_audit" else False)


def arm_metrics(result,moves,children):
    grades=result["grades"]
    q=qualified(grades,moves) if set(grades)==set(moves) else dict(direction=0,gap=None,status="deferred")
    exact=[m for m,r in grades.items() if value(r,m) is not None]
    compatible=[m for m in exact if not children[m]["terminal"] and not children[m]["in_check"]]
    return dict(qualification=q,exact_d30=len(exact),board_eligible_values=len(compatible),
                value_board_keys=[children[m]["board_key"] for m in compatible],
                complete_moves=sum(complete(r,m) for m,r in grades.items()),
                attempted_moves=len(grades),searches=len(result["attempts"]),
                deferred_moves=len(result["deferred"]),deep_nodes=sum(nodes(a["report"]) for a in result["attempts"]))


def summarize(groups):
    shared=0; actual=0; rows=[]; totals={a:Counter() for a in ARMS}; keys={a:set() for a in ARMS}
    for g in groups:
        s=sum(nodes(r) for r in g["discovery"].values())+sum(nodes(r) for r in g["cheap"].values())
        shared+=s; actual+=s
        row=dict(root=g["root"]["id"],group=g["root"]["group"],shared_nodes=s,arms={})
        if len(g["moves"])!=2:
            row["status"]="no_pair"; rows.append(row); continue
        for a in ARMS:
            r=arm_metrics(g["arms"][a],g["moves"],g["children"]); row["arms"][a]=r
            t=totals[a]
            for k in ("exact_d30","board_eligible_values","complete_moves","attempted_moves","searches","deferred_moves","deep_nodes"): t[k]+=r[k]
            keys[a].update(r["value_board_keys"])
            t["qualified_pairs"]+=bool(r["qualification"]["direction"])
            t["small_margin_pairs"]+=bool(r["qualification"]["direction"] and abs(r["qualification"]["gap"])<100)
            t["pair_"+r["qualification"]["status"]]+=1
        c,d=g["arms"]["hard_first"],g["arms"]["hard_audit"]
        if d["attempts"][:len(c["attempts"])]!=c["attempts"]:
            raise ValueError("Nested audit arm does not preserve hard-first grades")
        actual+=sum(row["arms"][a]["deep_nodes"] for a in ARMS[:3])
        actual+=row["arms"]["hard_audit"]["deep_nodes"]-row["arms"]["hard_first"]["deep_nodes"]
        row["audit_assigned"]=d["audit_assigned"]; row["audit_restored"]=len(d["attempts"])>len(c["attempts"])
        base=row["arms"]["fixed"]["qualification"]["direction"]
        for a in ARMS[1:]:
            x=row["arms"][a]["qualification"]["direction"]
            t=totals[a]
            t["both_same" if x and x==base else "opposite" if x and base else "policy_only" if x else "fixed_only" if base else "both_unresolved"]+=1
        rows.append(row)
    for a,t in totals.items():
        t["standalone_nodes"]=shared+t["deep_nodes"]
        t["distinct_board_eligible_values"]=len(keys[a])
    return dict(roots=len(groups),shared_nodes=shared,actual_experiment_nodes=actual,
                arms={a:dict(t) for a,t in totals.items()},rows=rows,
                limitations=["Fresh development roots, same source pool, not opening-family independent.",
                    "Hard-audit is a nested extension of hard-first, not a separate engine replicate.",
                    "Value labels are exact D30 and board eligibility only; native static parity and training acceptance not established.",
                    "Four-thread cold searches can differ. Fixed arm is not ground truth. No correctability estimate."])
