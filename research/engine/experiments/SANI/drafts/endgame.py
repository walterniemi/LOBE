"""Tablebase evidence helpers. Requires python-chess only when probing.

Caller provides a locally opened Syzygy tablebase, never downloads data.
WDL is from the current side to move; DTZ is not mate distance.
No approximation overrides a valid exact probe.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Probe:
    wdl: int
    dtz: int | None
    halfmove_clock: int
    history_known: bool


def probe(board, tablebase, *, history_known=False):
    # Syzygy does not cover positions with castling rights.
    if board.castling_rights or board.chess960 or not board.is_valid():
        return None
    try:
        wdl=tablebase.probe_wdl(board)
    except KeyError:
        return None
    if wdl not in (-2,-1,0,1,2):
        raise ValueError("unexpected WDL")
    try:
        dtz=tablebase.probe_dtz(board)
    except KeyError:
        dtz=None
    return Probe(wdl,dtz,board.halfmove_clock,history_known)


def raw_wdl_candidates(board, tablebase):
    """Nominate moves by child raw tablebase WDL only, NOT rule-50 optimal sets.
    Handles immediate checkmate/stalemate; does not resolve claim/repetition
    or DTZ boundary strategy. Missing one child means complete set unknown.
    """
    values={}
    for move in board.legal_moves:
        child=board.copy(stack=True)
        child.push(move)
        if child.is_checkmate():
            values[move.uci()]=2
        elif child.is_stalemate() or child.is_insufficient_material():
            values[move.uci()]=0
        else:
            result=probe(child,tablebase)
            if result is None:
                return None
            values[move.uci()]=-result.wdl
    if not values:
        return {"values":{},"nominees":[],"rule50_optimal":False}
    best=max(values.values())
    return {"values":values,"nominees":sorted(m for m,v in values.items() if v==best),
            "rule50_optimal":False}


def wdl_report(exact,predicted):
    """Five-state raw WDL agreement; no claim that labels solve rule-50 history."""
    a,b=list(exact),list(predicted)
    if len(a)!=len(b) or any(v not in (-2,-1,0,1,2) for v in a+b):
        raise ValueError("invalid WDL arrays")
    table=[[0]*5 for _ in range(5)]
    for x,y in zip(a,b): table[x+2][y+2]+=1
    n=len(a)
    return {"n":n,"exact_agreement":sum(x==y for x,y in zip(a,b))/n if n else None,
            "strict_win_to_strict_loss":sum(x==2 and y==-2 for x,y in zip(a,b)),
            "strict_loss_to_strict_win":sum(x==-2 and y==2 for x,y in zip(a,b)),
            "confusion_matrix":table,"class_order":[-2,-1,0,1,2]}
