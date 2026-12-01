"""Paired CPU-only output-layer fine-tuning from the same quantized P_hm N0."""
import argparse
from itertools import combinations
import json
from pathlib import Path
import sys

import chess
import numpy as np

from smallnet import SmallNet, cp_per_unit
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "N001"))
from networks import SMALL, file_hash, require_net, static_eval

STEPS, LR, TAU, MAX_CHANGE = 64, .08, 50., 4.


def pairs(children):
    selected = []
    for i, j in combinations(range(len(children)), 2):
        a, b = children[i], children[j]
        gaps = []
        for depth in ("26", "28", "30"):
            x, y = a["teacher"]["checkpoints"][depth], b["teacher"]["checkpoints"][depth]
            if x["status"] == y["status"] == "cp":
                gaps.append(x["report"]["cp"] - y["report"]["cp"])
        if len(gaps) == 3 and (min(gaps) >= 25 or max(gaps) <= -25):
            selected.append((i, j))
    return selected


def dataset(groups, n0):
    design, intercept, target, contrasts, pair_sign, boards = [], [], [], [], [], []
    counts = {}
    for g in groups:
        cs = [c for c in g["siblings"].values() if c["teacher_parent_cp"] is not None
              and c["small_static_child_stm"]["status"] == "ok" and not c["terminal"]]
        start = len(design)
        for child in cs:
            board = chess.Board(child["child_fen"])
            bucket, hidden, raw = n0.features(board)
            if raw != child["small_static_child_stm"]["raw_stm_units"]:
                raise ValueError(f"P_hm inference differs from native engine on {board.fen()}")
            # All children are opponent to move. The gradient is in the parent's POV.
            scale = -cp_per_unit(board)
            grad = np.zeros((8, 128))
            grad[bucket] = scale * (600 / 16384) * hidden
            design.append(grad.ravel())
            intercept.append(raw * scale)
            target.append(child["teacher_parent_cp"])
            boards.append(board)
        valid = pairs(cs)
        for i, j in valid:
            contrasts.append((start+i, start+j))
            pair_sign.append(np.sign(cs[i]["teacher_parent_cp"] - cs[j]["teacher_parent_cp"]))
        counts[g["root"]["id"]] = [len(cs), len(valid)]
    return dict(x=np.array(design).reshape(-1,1024), base=np.asarray(intercept), y=np.asarray(target),
                pairs=np.array(contrasts, dtype=int).reshape(-1,2), sign=np.asarray(pair_sign),
                boards=boards, by_root=counts)


def fit(data, with_ranking, *, initial=None, regularization=0., quant_aware=False):
    x, base, y = data["x"], data["base"], data["y"]
    left, right = data["pairs"].T
    sign = data["sign"]
    if not len(y) or not len(sign):
        raise ValueError("Insufficient qualified value or sibling labels for a matched experiment")
    diff = x[left] - x[right]
    delta, m, v = (np.zeros(1024) for _ in range(3))
    if regularization < 0:
        raise ValueError("Negative regularization")
    if quant_aware and initial is None:
        raise ValueError("Quantization-aware training requires original weights")
    for step in range(1, STEPS + 1):
        effective = delta
        if quant_aware:
            # Straight-through estimator: integer forward, continuous update.
            effective = np.clip(np.rint(initial + delta), -128, 127) - initial
        pred = base + x @ effective
        # Huber on errors scaled by tau. Both conditions see identical examples/steps.
        grad = x.T @ np.clip((pred-y)/TAU, -1, 1) / (len(y)*TAU)
        margin = sign * (pred[left]-pred[right]) / TAU
        rank_grad = diff.T @ (-sign * np.exp(-np.logaddexp(0, margin))) / (len(sign)*TAU)
        grad += float(with_ranking) * rank_grad
        grad += regularization * delta / len(delta)
        m = .9*m + .1*grad
        v = .999*v + .001*grad*grad
        delta = np.clip(delta - LR*(m/(1-.9**step))/(np.sqrt(v/(1-.999**step))+1e-8),
                        -MAX_CHANGE, MAX_CHANGE)
    return delta.reshape(8,128)


def score(data, model, exe, net):
    pred = []
    for board in data["boards"]:
        native = static_eval(exe, net, board)
        if native["raw_stm_units"] != model.features(board)[2]:
            raise ValueError("Exported N002 evaluation disagrees with native engine")
        pred.append(-native["raw_cp"])
    pred = np.array(pred)
    left, right = data["pairs"].T
    signed = data["sign"]*(pred[left]-pred[right])
    return dict(children=len(pred), mae_cp=float(np.mean(abs(pred-data["y"]))) if len(pred) else None,
                reliable_pairs=len(signed), correct=int(sum(signed>0)), tied=int(sum(signed==0)),
                inverted=int(sum(signed<0)), parent_cp=pred.tolist())


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--guarded", action="store_true", help="Separate matched pair: integer-forward proxy and L2 weight-drift penalty")
    for key in ("study", "small-net", "small", "out"):
        p.add_argument("--" + key, type=Path, required=True)
    a = p.parse_args()
    require_net(a.small_net, SMALL)
    groups = [json.loads((a.study / f"group-{i:02}.json").read_text()) for i in range(40)]
    manifest = json.loads((a.study / "manifest.json").read_text())
    if file_hash(a.small) != manifest["small_sha256"]:
        raise ValueError("Expected the original smallnet engine")
    n0 = SmallNet(a.small_net.read_bytes())
    sets = {s: dataset([g for g in groups if g["root"]["split"] == s], n0) for s in ("train","holdout")}
    if {g["root"]["game"] for g in groups if g["root"]["split"] == "train"} & {
            g["root"]["game"] for g in groups if g["root"]["split"] == "holdout"}:
        raise ValueError("Shared game between splits")
    # Fixed before scoring either candidate. No stopping/selection using held-out labels.
    initial = np.concatenate([stack[-1][1][0] for stack in n0.stacks])
    regularization = .01 if a.guarded else 0.
    weights = {key: fit(sets["train"], ranking, initial=initial,
                        regularization=regularization, quant_aware=a.guarded)
               for key, ranking in (("value", False), ("rank", True))}
    a.out.mkdir(parents=True, exist_ok=False)
    summary = dict(n0_sha256=SMALL["sha256"], corpus_sha256=manifest["roots_sha256"], steps=STEPS,
                   lr=LR, tau_cp=TAU, max_weight_delta=MAX_CHANGE, trainable_weights=1024,
                   guarded=a.guarded, regularization=regularization, quant_aware=a.guarded,
                   by_root={s:d["by_root"] for s,d in sets.items()}, models={})
    for name in ("n0","value","rank"):
        net = a.small_net
        if name != "n0":
            net = a.out / (name + ".nnue")
            net.write_bytes(n0.export(weights[name]))
        model = SmallNet(net.read_bytes())
        changes = np.stack([stack[-1][1][0] - original[-1][1][0]
                            for stack, original in zip(model.stacks, n0.stacks)])
        summary["models"][name] = dict(sha256=file_hash(net), bytes=net.stat().st_size,
            changed_weights=int(np.count_nonzero(changes)),
            changed_by_bucket=np.count_nonzero(changes, axis=1).tolist(),
            max_abs_weight_change=int(np.max(abs(changes))),
            rms_weight_change=float(np.sqrt(np.mean(changes.astype(float)**2))),
            bytes_changed=sum(a != b for a,b in zip(n0.data,model.data)),
            metrics={s:score(d,model,a.small,net) for s,d in sets.items()})
    (a.out/"fit.json").write_text(json.dumps(summary, indent=2)+"\n")
    if len({m["sha256"] for m in summary["models"].values()}) != 3:
        print("Some exported weights coincide after quantization", file=sys.stderr)


if __name__ == "__main__":
    main()
