"""POL-001: offline low-rank candidate ordering with NumPy.

Learn a residual over a caller-supplied ordering score, NOT a CP evaluation.
Inputs use root information only; labels must be qualified root-aligned
sibling preferences. Never use this module as a pruning bound.
"""
from dataclasses import dataclass
import numpy as np


def candidate_features(board, move):
    import chess
    from .geo001 import PIECE_VALUE, relative_geometry
    if not board.is_legal(move):
        raise ValueError("illegal move")
    p = board.piece_at(move.from_square)
    victim = board.piece_at(move.to_square)
    value = 100 if board.is_en_passant(move) else PIECE_VALUE[victim.piece_type] if victim else 0
    promotion = PIECE_VALUE.get(move.promotion,0)
    quiet = not board.is_capture(move) and not move.promotion
    child = board.copy(stack=False)
    child.push(move)
    a,b = relative_geometry(board,board.turn),relative_geometry(child,board.turn)
    return np.array([1.,p.piece_type/6,PIECE_VALUE[p.piece_type]/900,
                     value/900,promotion/900,float(quiet),float(board.gives_check(move)),
                     float(board.is_castling(move)),
                     abs(chess.square_file(move.to_square)-3.5)/3.5,
                     abs(chess.square_rank(move.to_square)-3.5)/3.5,
                     *[(b[k]-a[k])/16 for k in sorted(a)]],dtype=float)


def position_features(board):
    from .geo001 import relative_geometry
    a = relative_geometry(board)
    return np.array([1.,len(board.piece_map())/32,float(board.is_check()),
                     min(board.halfmove_clock,100)/100,
                     *[a[k]/16 for k in sorted(a)]],dtype=float)


@dataclass
class Pair:
    position: np.ndarray
    preferred: np.ndarray
    inferior: np.ndarray
    root_id: str
    baseline_gap: float = 0.0  # already in ranking-logit units
    weight: float = 1.0


@dataclass
class Model:
    position_projection: np.ndarray
    move_projection: np.ndarray

    def score(self, position, move, baseline=0.):
        return float(baseline+(position@self.position_projection)@(move@self.move_projection))

    def export_integer(self, scale):
        if not np.isfinite(scale) or scale<=0:
            raise ValueError("positive finite scale required")
        # No runtime activation quantization; only parameter export for analysis.
        a=np.rint(self.position_projection*scale)
        b=np.rint(self.move_projection*scale)
        if not all(np.all(np.isfinite(x)) and np.max(np.abs(x))<=32767 for x in (a,b)):
            raise OverflowError("int16 parameter range exceeded")
        return a.astype(np.int16),b.astype(np.int16)


def fit(pairs, *, rank=8, epochs=50, lr=.03, l2=1e-3, seed=1):
    """Explicit caller-driven batch SGD. No file writes or engine calls.
    Root-balanced logistic preference loss; report training loss, not strength.
    """
    if not pairs or rank<=0 or epochs<0 or lr<=0 or l2<0:
        raise ValueError("invalid fitting settings")
    x=np.stack([p.position for p in pairs]).astype(float)
    d=np.stack([p.preferred-p.inferior for p in pairs]).astype(float)
    gap=np.asarray([p.baseline_gap for p in pairs],float)
    raw=np.asarray([p.weight for p in pairs],float)
    if not all(np.all(np.isfinite(a)) for a in (x,d,gap,raw)) or np.any(raw<=0):
        raise ValueError("invalid features or weights")
    from collections import defaultdict
    totals=defaultdict(float)
    for p in pairs: totals[p.root_id]+=p.weight
    w=np.array([p.weight/totals[p.root_id]/len(totals) for p in pairs])
    rng=np.random.default_rng(seed)
    A=rng.normal(0,.05,(x.shape[1],rank))
    B=rng.normal(0,.05,(d.shape[1],rank))
    losses=[]
    for _ in range(epochs):
        u,v=x@A,d@B
        margin=gap+np.sum(u*v,axis=1)
        losses.append(float(w@np.logaddexp(0.,-margin)+.5*l2*(np.sum(A*A)+np.sum(B*B))))
        residual=-w*np.exp(-np.logaddexp(0.,margin))
        ga=x.T@(residual[:,None]*v)+l2*A
        gb=d.T@(residual[:,None]*u)+l2*B
        A-=lr*ga
        B-=lr*gb
        if not np.all(np.isfinite(A)) or not np.all(np.isfinite(B)):
            raise FloatingPointError("nonfinite model")
    return Model(A,B),losses
