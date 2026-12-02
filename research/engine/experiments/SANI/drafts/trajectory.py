"""E017/VOC feature extraction from completed iterative-deepening telemetry.

Only consume observations available before the intervention decision.
No entropy from unrelated aspiration bounds or incompletely searched siblings.
"""
from dataclasses import dataclass
from math import exp, log, isfinite
from .evidence import CPInterval


@dataclass(frozen=True)
class Iteration:
    depth: int
    nodes: int
    move: str
    score: CPInterval | None
    completed: bool = True


def trajectory_features(records, node_cap):
    if node_cap<0:
        raise ValueError("invalid cap")
    if any(r.nodes<0 or r.depth<0 for r in records):
        raise ValueError("invalid telemetry")
    if any(a.nodes>b.nodes for a,b in zip(records,records[1:])):
        raise ValueError("nonmonotonic nodes")
    # Latest complete exact entry per iteration; never look past intervention.
    by_depth={}
    for r in records:
        if r.nodes<=node_cap and r.completed and r.score is not None and r.score.exact:
            by_depth[r.depth]=r
    arr=[by_depth[d] for d in sorted(by_depth)]
    changes=sum(a.move!=b.move for a,b in zip(arr,arr[1:]))
    differences=[b.score.low-a.score.low for a,b in zip(arr,arr[1:])]
    same_move_diffs=[b.score.low-a.score.low for a,b in zip(arr,arr[1:])
                     if a.move==b.move]
    persistence=0
    for r in reversed(arr):
        if r.move!=arr[-1].move:
            break
        persistence+=1
    displaced=next((r.move for r in reversed(arr) if r.move!=arr[-1].move),None) if arr else None
    return {"completed_exact_iterations":len(arr),"leader_changes":changes,
            "leader_persistence":persistence,"displaced_leader":displaced,
            "current_leader":arr[-1].move if arr else None,
            "last_score_change":differences[-1] if differences else None,
            "mean_absolute_same_move_change":
                sum(map(abs,same_move_diffs))/len(same_move_diffs) if same_move_diffs else None,
            "last_completed_depth":arr[-1].depth if arr else None,
            "remaining_nodes":node_cap-arr[-1].nodes if arr else node_cap}


def score_entropy(scores, temperature=100., *, comparable_complete=False):
    """Softmax score entropy, NOT calibrated uncertainty.
    Caller must establish same root perspective, comparable depth, complete
    candidate set and exact scores. Bounded/mate reports are excluded upstream.
    """
    if not comparable_complete:
        raise ValueError("candidate comparability not established")
    if not scores or not isfinite(temperature) or temperature<=0:
        raise ValueError("invalid scores or temperature")
    if any(not s.exact for s in scores):
        raise ValueError("exact scores required")
    v=[s.low for s in scores]
    top=max(v)
    e=[exp((x-top)/temperature) for x in v]
    z=sum(e)
    p=[x/z for x in e]
    return -sum(x*log(x,2) for x in p if x>0)
