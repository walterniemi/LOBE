"""Build the exact retrospective schedule from the two frozen native archives."""
import hashlib
import json
import zipfile
from collections import Counter

R1_SHA="324b903f51f1e9710d9074012d9b5193f24d5ec55be39a702a6c6da6e80782b6"
OBS_SHA="54952561fa08c3a9c76409cb37494bc68686b71cc58cadfa3da0c4ca075731fc"
REF_SHA="da9fa4db18155ca0cfca3354f2c1187f9d62334e0a9deb68f5b443e8d0e6ff82"
NET_SHA="1a298aa575a085434d29027978dc36867fe9c5bcea9376654b7a8eba1e52dfc2"
FIELDS=("move","iteration","order","reduced","nominal","alpha","original","before","support","archived_attempt")
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def load(z,name):
    return json.loads(z.read(name))
def require(ok,why):
    if not ok: raise ValueError(why)
def schedule(r1,obs):
    require(sha(r1)==R1_SHA and sha(obs)==OBS_SHA,"Frozen archive SHA-256 mismatch")
    with zipfile.ZipFile(r1) as rz, zipfile.ZipFile(obs) as oz:
        require(rz.testzip() is None and oz.testzip() is None,"ZIP integrity")
        m=load(rz,"manifest.json"); om=load(oz,"manifest.json")
        require(m["status"]==om["status"]=="completed" and m["net_sha256"]==om["net_sha256"]==NET_SHA
                and m["observatory_sha256"]==OBS_SHA and m["hash_mib"]==om["hash_mib"]==32
                and m["threads"]==om["threads"]==1,"Archive provenance")
        rows=[json.loads(x) for x in rz.read("positions.jsonl").splitlines()]
        require(rows==[json.loads(x) for x in oz.read("positions.jsonl").splitlines()],"Position history mismatch")
        traces={(x["id"],x["budget"]):load(oz,x["trace"]) for x in om["roots"]}
        cases={}
        for row in m["roots"]:
            e=row["event"]
            if not e: continue
            pid,b=row["id"],row["budget"]
            key=(pid,b,*(e[k] for k in FIELDS))
            v=[v for v in traces[pid,b]["visits"] if v["rejected"] and v["move"]==e["move"]
               and v["attempt"]==e["archived_attempt"] and v["iteration"]==e["iteration"]
               and v["order"]==e["order"] and v["reduced"]==e["reduced"] and v["nominal"]==e["nominal"]
               and v["alpha"]==e["alpha"] and v["reduced_value"]==e["original"]
               and v["prior_leaders"]==e["support"] and v["before"]+v["cost"]==e["before"]]
            require(len(v)==1,"Nonunique archived visit")
            start=e["before"]-v[0]["reduced_nodes"]
            require(v[0]["before"]<=start<=e["before"],"Invalid child start")
            if key in cases:
                c=cases[key]
                require(c["event"]==e and c["baseline"]==row["baseline"] and c["r1_best"]==row["best"]
                        and c["r1_nodes"]==row["summary"]["nodes"],"Duplicate policy outcome mismatch")
                c["policies"].append(row["policy"])
            else:
                cases[key]=dict(id=pid,budget=b,event=e,start=start,baseline=row["baseline"],
                    baseline_nodes=traces[pid,b]["summary"]["nodes"],r1_best=row["best"],
                    r1_nodes=row["summary"]["nodes"],policies=[row["policy"]])
        result=list(cases.values())
        require(len(result)==108 and sum(len(c["policies"]) for c in result)==125,"Schedule size")
        require(Counter(c["budget"] for c in result)=={50000:24,100000:27,200000:28,500000:29},"Budget distribution")
        for i,c in enumerate(result): c["case"]=i
        return rows,result
def selector(c,action):
    e=c["event"]
    return " ".join(map(str,(action,e["move"],e["archived_attempt"],e["iteration"],e["order"],
        e["reduced"],e["nominal"],e["alpha"],e["original"],e["support"],c["start"],e["before"])))
