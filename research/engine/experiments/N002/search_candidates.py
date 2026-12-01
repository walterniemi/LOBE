"""Replay all held-out games with N0 and both exports, then grade any new moves."""
from argparse import ArgumentParser
from collections import Counter
from contextlib import ExitStack
import json
from pathlib import Path

import chess.engine
from recover import analyse, configure, exact_cp, file_hash, limited_search, replay, require_net, NATIVE
from report import supported


def main():
    p = ArgumentParser(description=__doc__)
    for arg in ("study","models","full","small","full-net","small-net","out"):
        p.add_argument("--"+arg,type=Path,required=True)
    p.add_argument("--independent-from",type=Path,help="Original training study; evaluate all 40 new roots without training")
    a = p.parse_args()
    config = json.loads((a.study/"manifest.json").read_text())
    fit = json.loads((a.models/"fit.json").read_text())
    if file_hash(a.small) != config["small_sha256"] or file_hash(a.full) != config["full_sha256"]:
        raise ValueError("Mismatched binaries")
    require_net(a.full_net,NATIVE)
    nets = dict(n0=a.small_net, value=a.models/"value.nnue", rank=a.models/"rank.nnue")
    for key,net in nets.items():
        if file_hash(net)!=fit["models"][key]["sha256"]:
            raise ValueError(f"Wrong {key} network")
    groups=[json.loads((a.study/f"group-{i:02}.json").read_text()) for i in range(40)]
    if a.independent_from:
        original=json.loads((a.independent_from/"manifest.json").read_text())
        if fit["corpus_sha256"]!=original["roots_sha256"]:
            raise ValueError("Model not trained on supplied original study")
        prior=[json.loads((a.independent_from/f"group-{i:02}.json").read_text())["root"]
               for i in range(40)]
        roots=[g["root"] for g in groups]
        for key in (lambda r:r["game"], lambda r:" ".join(r["fen"].split()[:4])):
            if {key(r) for r in prior} & {key(r) for r in roots}:
                raise ValueError("Independent corpus overlaps original study")
        selected=groups
    else:
        if fit["corpus_sha256"]!=config["roots_sha256"]:
            raise ValueError("Model/study corpus mismatch; use explicit independent mode")
        selected=[g for g in groups if g["root"]["split"]=="holdout"]
    results=[]
    with ExitStack() as st:
        engines={k:configure(st,a.small,net) for k,net in nets.items()}
        for i,g in enumerate(selected):
            board=replay(g["root"])
            picks={}
            for j,(b,limit) in enumerate([("100000",chess.engine.Limit(nodes=100000)),
                                          ("200ms",chess.engine.Limit(time=.2))]):
                order=list(engines)
                k=(i+j)%3
                picks[b]={name:analyse(engines[name],board,limit) for name in order[k:]+order[:k]}
            results.append(dict(id=g["root"]["id"],runs=picks))
    with ExitStack() as st:
        teacher=configure(st,a.full,a.full_net,4,512)
        for g,r in zip(selected,results):
            r["extra_grades"]={}
            for picks in r["runs"].values():
                for hit in picks.values():
                    uci=hit["move"]
                    if uci not in g["siblings"]:
                        res=limited_search(teacher,replay(g["root"]),uci,30,config["node_cap"])
                        r["extra_grades"][uci]={k:res[k] for k in ("target_status","checkpoints","nodes")}
                        g["siblings"][uci]={"teacher_parent_cp":exact_cp(res,30)}
                    hit["supported"]=supported(g,uci)
    by_budget={}
    for b in ("100000","200ms"):
        by_budget[b]={}
        for name in nets:
            counts=Counter()
            for r in results:
                hit=r["runs"][b][name]
                counts[{True:"supported",False:"inferior",None:"unknown"}[hit["supported"]]]+=1
                counts["different_from_n0"]+=hit["move"]!=r["runs"][b]["n0"]["move"]
            by_budget[b][name]=dict(counts)
    with a.out.open("x") as f:
        print(json.dumps(dict(holdout=results,summary=by_budget,independent=bool(a.independent_from),
                              corpus_sha256=config["roots_sha256"],model_source_sha256=fit["corpus_sha256"])),file=f)


if __name__ == "__main__":
    main()
