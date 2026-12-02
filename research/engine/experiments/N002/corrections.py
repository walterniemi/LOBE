"""Read-only correction maps and bucket coverage for N002 exported models."""
import argparse
from collections import defaultdict
from itertools import combinations
import json
from pathlib import Path
import sys
import chess
import numpy as np

from smallnet import SmallNet
from fit import pairs
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "N001"))
from networks import file_hash, require_net, SMALL, static_eval


def summarize(rows):
    if not rows:
        return {"children": 0}
    old = np.asarray([r["n0_cp"] for r in rows])
    new = np.asarray([r["candidate_cp"] for r in rows])
    target = np.asarray([r["teacher_cp"] for r in rows])
    return dict(children=len(rows), roots=len({r["id"] for r in rows}),
                mae_n0=float(np.mean(abs(old-target))),
                mae_candidate=float(np.mean(abs(new-target))),
                mean_correction_cp=float(np.mean(new-old)),
                max_abs_correction_cp=int(np.max(abs(new-old))),
                improved=int(np.sum(abs(new-target)<abs(old-target))),
                worsened=int(np.sum(abs(new-target)>abs(old-target))),
                equal=int(np.sum(abs(new-target)==abs(old-target))))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("study", "models", "small", "small-net", "out"):
        p.add_argument("--"+key, type=Path, required=True)
    a = p.parse_args()
    require_net(a.small_net, SMALL)
    manifest = json.loads((a.study/"manifest.json").read_text())
    fit = json.loads((a.models/"fit.json").read_text())
    if (file_hash(a.small) != manifest["small_sha256"]
            or fit["corpus_sha256"] != manifest["roots_sha256"]
            or fit["n0_sha256"] != SMALL["sha256"]):
        raise ValueError("Study/model identity mismatch")
    groups = [json.loads((a.study/f"group-{i:02}.json").read_text()) for i in range(40)]
    result = {}
    for name in ("value", "rank"):
        net = a.models/(name+".nnue")
        if file_hash(net) != fit["models"][name]["sha256"]:
            raise ValueError("Candidate hash mismatch")
        model = SmallNet(net.read_bytes())
        rows, pair_rows = [], []
        for g in groups:
            root = g["root"]
            selected = [(m,c) for m,c in g["siblings"].items()
                        if c["teacher_parent_cp"] is not None
                        and c["small_static_child_stm"]["status"] == "ok"
                        and not c["terminal"]]
            start = len(rows)
            for move,c in selected:
                board = chess.Board(c["child_fen"])
                native = static_eval(a.small, net, board)
                bucket, _, raw = model.features(board)
                if native["raw_stm_units"] != raw:
                    raise ValueError("Candidate inference parity failed")
                rows.append(dict(id=root["id"], game=root["game"], group=root["group"],
                                 split=root["split"], move=move, bucket=bucket,
                                 fen=c["child_fen"], teacher_cp=c["teacher_parent_cp"],
                                 n0_cp=-c["small_static_child_stm"]["raw_cp"],
                                 candidate_cp=-native["raw_cp"],
                                 n0_adjusted_cp=-c["small_static_child_stm"]["adjusted_cp"],
                                 candidate_adjusted_cp=-native["adjusted_cp"]))
            for i,j in pairs([c for _,c in selected]):
                x,y = rows[start+i],rows[start+j]
                sign = 1 if x["teacher_cp"] > y["teacher_cp"] else -1
                before = sign*(x["n0_cp"]-y["n0_cp"])
                after = sign*(x["candidate_cp"]-y["candidate_cp"])
                pair_rows.append(dict(id=root["id"], split=root["split"], group=root["group"],
                                      moves=[x["move"],y["move"]], before=before, after=after,
                                      corrected=before<=0 and after>0, regressed=before>0 and after<=0))
        summary = {}
        for split in ("train","holdout"):
            subset = [r for r in rows if r["split"]==split]
            pp = [r for r in pair_rows if r["split"]==split]
            summary[split] = dict(all=summarize(subset),
                                  buckets={str(b):summarize([r for r in subset if r["bucket"]==b])
                                           for b in range(8)},
                                  categories={g:summarize([r for r in subset if r["group"]==g])
                                              for g in sorted({r["group"] for r in subset})},
                                  pairs=dict(count=len(pp), corrected=sum(r["corrected"] for r in pp),
                                             regressed=sum(r["regressed"] for r in pp)))
        result[name] = dict(summary=summary, children=rows, pairs=pair_rows)
    with a.out.open("x",encoding="utf8") as f:
        json.dump(dict(schema="n002-corrections-v1", models=result),f,indent=2,allow_nan=False)


if __name__=="__main__":
    main()
