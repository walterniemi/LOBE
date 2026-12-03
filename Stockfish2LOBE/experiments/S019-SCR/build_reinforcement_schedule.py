"""Frozen H1 journal schedule; no engine execution."""
import hashlib
import json
import zipfile
from collections import Counter

H_SHA="72336f323575712a85cba08cc6f305d899bbdcea1298deed948f7353c61acd5c"
H_COMMIT="014463d9070483512b1a76be5aa55c58478ecbc9"
NET_SHA="1a298aa575a085434d29027978dc36867fe9c5bcea9376654b7a8eba1e52dfc2"
REPLAY_SHA="eff0e71412908054cbca580c91b4061424c1390189824ebf2dfeb5c1d5eaf4ee"
REF_SHA="da9fa4db18155ca0cfca3354f2c1187f9d62334e0a9deb68f5b443e8d0e6ff82"
FIELDS=("table","context","a","b","before","bonus","after")
BOUNDS={1:7183,2:7183,3:30000,4:8192}
SMOKE={5,12,60,79}

def require(ok,why):
    if not ok: raise ValueError(why)

def frozen(path):
    require(hashlib.sha256(path.read_bytes()).hexdigest()==H_SHA,"Frozen S019-H SHA-256 mismatch")
    with zipfile.ZipFile(path) as z:
        require(z.testzip() is None,"ZIP integrity")
        m=json.loads(z.read("manifest.json"))
        require(m["status"]=="completed" and m["source"]==H_COMMIT and m["network_sha256"]==NET_SHA
                and m["replay_sha256"]==REPLAY_SHA and m["referee_sha256"]==REF_SHA and m["threads"]==1
                and m["hash_mib"]==32 and not m["smoke"] and m["cases"]==61,"Frozen H provenance")
        rows=[json.loads(x) for x in z.read("positions.jsonl").splitlines()]
        cases=json.loads(z.read("schedule.json"))
        records={(x["case"],x["arm"]):x for x in m["results"]}
        require(len(records)==len(m["results"])==305 and len({c["case"] for c in cases})==len(cases)==61,"H population")
        count=changed=active=choices=0
        for c in cases:
            k=c["case"];p0=records[k,"P0"];b=records[k,"B"];r0=records[k,"R0"]
            require(p0["best"]==c["baseline"] and r0["best"]==b["best"] and b["mutations"]==r0["mutations"],"Journal pairing")
            require(all(records[k,a]["provenance"]["original"]==p0["provenance"]["original"] for a in ("R0","H","B","HB")),"Original provenance")
            e=b["event"];p=b["provenance"]["extra"];j=b["journal"];ms=b["mutations"]
            require(p["reason_name"]=="tt" and p["nodes"]==p["writes"]==p["penalties"]==p["qcalls"]==0
                    and p["calls"]==1 and e["completed"]==e["visit_complete"]==1
                    and e["original"]==e["recovered"]==e["final"] and e["before"]==e["after"]==e["visit_end"]
                    and j["restored"]==1 and j["post_counter"]==p["stop_before"] and not j["overflow"] and not j["unknown_context"],"B control invalid")
            require(len(ms)==j["entries"]==p["history"] and len(ms) in (0,4),"Journal size")
            require([x["table"] for x in ms] in ([],[1,2,3,4]),"Frozen table sequence")
            for i,x in enumerate(ms):
                require(x["seq"]==i and x["hook"]==1 and all(type(x[f]) is int for f in FIELDS),"Mutation identity")
                t=x["table"];d=BOUNDS[t];v=x["before"];b0=max(-d,min(d,x["bonus"]))
                require(-d<=v<=d and x["after"]==v+b0-int(v*abs(b0)/d),"Mutation arithmetic")
                require(0<=x["context"]<({1:2,2:5,3:4096,4:8192}[t]) and 0<=x["a"]<(65536 if t<=2 else 16)
                        and (x["b"]==0 if t<=2 else 0<=x["b"]<64),"Mutation coordinates")
            # Check actual raw journal, not just its parsed copy.
            raw=z.read(f"c{k:03}-B.stderr.txt").decode().splitlines()
            parsed=[{key:int(val) for key,val in (f.split("=",1) for f in line.split()[1:])} for line in raw if line.startswith("LOBE_H_MUT ")]
            require(parsed==ms,"Raw B journal mismatch")
            count+=len(ms);changed+=sum(x["before"]!=x["after"] for x in ms);active+=bool(ms);choices+=b["best"]!=c["baseline"]
            c["mutations"]=ms
        require((count,changed,active,choices)==(212,204,53,9),"Frozen mutation totals")
        require(Counter(c["budget"] for c in cases)=={50000:13,100000:15,200000:16,500000:17},"Budget distribution")
        return rows,cases,records

def encode(c,mask):
    require(type(mask) is int and 0<=mask<=15,"Invalid mask")
    ms=c["mutations"]
    return " ".join(map(str,[mask,len(ms)]+[x[f] for x in ms for f in FIELDS]))
