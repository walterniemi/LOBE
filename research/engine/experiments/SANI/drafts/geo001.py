"""GEO-001: standard chess feature reference (requires python-chess).

Absolute piece-square features + explicitly separate relational geometry.
Board recomputation is an oracle for future native deltas, NOT a speed claim.
No opening symmetry or king-bucket equivalence is assumed.
"""
from dataclasses import dataclass
from .isa001 import Delta

PIECE_FEATURES = 12*64
# Stable standard piece-type IDs (pawn through king).
PIECE_VALUE = {1:100,2:320,3:330,4:500,5:900,6:0}


def piece_id(piece, square):
    return (int(piece.color)*6 + piece.piece_type-1)*64 + square


def piece_features(board):
    return tuple(sorted(piece_id(p,sq) for sq,p in board.piece_map().items()))


def state_key(board):
    """Conservative key includes available game history. FEN alone isn't history."""
    return (board.chess960,board.root().fen(en_passant="fen"),
            tuple(m.uci() for m in board.move_stack),
            board.fen(en_passant="fen"))


def geometry(board, color):
    """Pseudo-attacks (not legal moves); pins counted separately.
    Overlap counts are coordination proxies, not tactical labels.
    """
    import chess  # legal-board feature extraction only
    out = dict(mobility=0, defended=0, attacked_enemy=0, king_ring_hits=0,
               overlap=0,pins=0,pawn_chain=0, passed_pawns=0,
               promotion_ready=0, pawn_attacks_major=0)
    hits = [0]*64
    enemy_king = board.king(not color)
    ring = set(chess.SquareSet(chess.BB_KING_ATTACKS[enemy_king])) if enemy_king is not None else set()
    own = board.occupied_co[color]
    enemy = board.occupied_co[not color]
    for square in chess.scan_forward(own):
        p = board.piece_at(square)
        attacks = board.attacks(square)
        out["mobility"] += len(attacks & ~chess.SquareSet(own))
        out["defended"] += len(attacks & chess.SquareSet(own))
        out["attacked_enemy"] += len(attacks & chess.SquareSet(enemy))
        out["king_ring_hits"] += len(attacks & chess.SquareSet(ring))
        out["pins"] += int(board.is_pinned(color,square))
        for t in attacks:
            hits[t] += 1
        if p.piece_type == chess.PAWN:
            out["pawn_chain"] += len(attacks & board.pieces(chess.PAWN,color))
            out["pawn_attacks_major"] += len(attacks & (board.pieces(chess.ROOK,not color) | board.pieces(chess.QUEEN,not color)))
            f,r = chess.square_file(square),chess.square_rank(square)
            forward = 1 if color else -1
            blocked = any(abs(chess.square_file(t)-f)<=1 and
                          (chess.square_rank(t)-r)*forward>0
                          for t in board.pieces(chess.PAWN,not color))
            out["passed_pawns"] += int(not blocked)
            if r==(6 if color else 1):
                out["promotion_ready"] += int(board.piece_at(square+8*forward) is None)
    out["overlap"] = sum(n*(n-1)//2 for n in hits)
    return out


def relative_geometry(board, color=None):
    color = board.turn if color is None else color
    a,b = geometry(board,color),geometry(board,not color)
    return {k:a[k]-b[k] for k in a}


@dataclass(frozen=True)
class MoveDelta:
    uci: str
    delta: Delta
    before: tuple
    after: tuple


def legal_delta(board, move):
    """Copy and play one legal move; handles castling, en passant, promotion."""
    if not board.is_legal(move):
        raise ValueError("illegal move")
    child = board.copy(stack=True)
    child.push(move)
    return MoveDelta(move.uci(),Delta.between(piece_features(board),piece_features(child)),
                     state_key(board),state_key(child))


class BoardISA:
    """Lockstep board/ISA state for caller-driven make/unmake checks."""
    def __init__(self, board, model):
        if len(model.embeddings)!=PIECE_FEATURES or model.max_active<32:
            raise ValueError("expected 768 piece-square rows and capacity >=32")
        self.board = board.copy(stack=True)
        self.state = model.state(piece_features(self.board))
        self._undo = []

    def push(self, move):
        change = legal_delta(self.board,move)
        inverse = self.state.apply(change.delta)
        try:
            self.board.push(move)
        except Exception:
            self.state.apply(inverse)
            raise
        self._undo.append((change,inverse))
        return self.state.score()

    def pop(self):
        if not self._undo:
            raise IndexError("no locally pushed move")
        change,inverse = self._undo[-1]
        if state_key(self.board)!=change.after:
            raise RuntimeError("external board mutation")
        self.state.apply(inverse)
        self.board.pop()
        self._undo.pop()
        return self.state.score()

    def verify(self):
        expected = self.state.model.state(piece_features(self.board))
        return expected.snapshot()==self.state.snapshot() and self.state.verify()
