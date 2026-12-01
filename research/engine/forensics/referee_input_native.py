"""Strict adapter for completed E018 root-relief pilot ZIP archives."""
import hashlib
import io
import json
import zipfile

PIN="edb0d9db6731067ec50ce619ff372b463bc4dd5d"
F_SHA="0c6b013d0f257ad25a4060a861a17186e86208adebe82e4282040a6bf5585b99"
NET_SHA="1a298aa575a085434d29027978dc36867fe9c5bcea9376654b7a8eba1e52dfc2"
BUDGETS=(100000,250000)
MODES=("F","relief")

def rows(raw):
    return [json.loads(l) for l in raw.splitlines() if l.strip()]

def signature(r):
    return (r["move"],r["nodes"],[(x["depth"],x["seldepth"],x["nodes"],x["cp"],x["mate"],
                                  x["lowerbound"],x["upperbound"],x["pv"]) for x in r["uci_lines"]])

def load_native(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        names=z.namelist()
        required={"manifest.json","summary.json","positions.jsonl","screen.jsonl","perft.log"}
        if len(names)!=len(set(names)) or not required.issubset(names) or "error.json" in names:
            raise ValueError("Incomplete native archive")
        m=json.loads(z.read("manifest.json"));summary=json.loads(z.read("summary.json"))
        corpus=z.read("positions.jsonl");rr=rows(z.read("screen.jsonl"))
        if b"Nodes searched: 197281" not in z.read("perft.log"):raise ValueError("Perft evidence missing")
    pp=rows(corpus);positions={p["id"]:p for p in pp}
    if (m["schema"]!="e018-root-relief-v1" or m["source_pin"]!=PIN
        or m["baseline_sha256"]!=F_SHA or m["nnue_sha256"]!=NET_SHA
        or tuple(m["budgets"])!=BUDGETS or m["threads"]!=1 or m["hash_mib"]!=32
        or hashlib.sha256(corpus).hexdigest()!=m["corpus_sha256"]
        or len(pp)!=len(positions) or not pp or m["positions"]!=list(positions)
        or summary["status"]!="complete" or summary["gates"]!=len(pp)
        or summary["pairs"]!=len(pp)*len(BUDGETS)):
        raise ValueError("Native manifest, corpus or summary mismatch")
    gates=set();grid={};changed=triggers=0
    for r in rr:
        if r["type"]=="gate":
            pid=r["position_id"]
            if pid not in positions or pid in gates or r["passed"] is not True or signature(r["baseline"])!=signature(r["disabled"]):
                raise ValueError("Invalid disabled-policy gate")
            gates.add(pid)
        elif r["type"]=="decision_pair":
            pid=r["position"]["id"];b=r["nodes_budget"];res=r["results"]
            if r["position"]!=positions.get(pid) or b not in BUDGETS or set(res)!=set(MODES):
                raise ValueError("Invalid decision pair")
            for mode,v in res.items():
                k=(b,pid,mode)
                if k in grid or not v["move"] or not v["uci_lines"] or not isinstance(v["nodes"],int) or v["nodes"]<=0:
                    raise ValueError("Missing or duplicate decision")
                grid[k]=v["move"]
            t=sum(e.startswith("LOBE_E018 trigger ") for e in res["relief"]["events"])
            if t>1 or res["F"]["events"]:raise ValueError("Invalid intervention")
            triggers+=t;changed+=res["F"]["move"]!=res["relief"]["move"]
        else:raise ValueError("Unknown native record")
    expected={(b,pid,mode) for b in BUDGETS for pid in positions for mode in MODES}
    if gates!=set(positions) or set(grid)!=expected or changed!=summary["changed_moves"] or triggers!=summary["triggered_searches"]:
        raise ValueError("Incomplete native grid or inconsistent summary")
    return corpus,positions,grid

def latest_native(directory):
    # Exclude referee outputs and build-only/incomplete screens.
    for path in sorted(directory.glob("e018-*.zip"),reverse=True):
        if path.name.startswith("e018-referee-"):continue
        try:
            load_native(path.read_bytes())
        except (ValueError,KeyError,TypeError,zipfile.BadZipFile):
            continue
        return path
    raise ValueError("No completed native E018 screen; run menu option 6 first")
