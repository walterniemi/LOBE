"""LOBE-07: root-only material-complexity preference; no search modification."""
import chess

def same_material(board):
    return all(len(board.pieces(t, chess.WHITE)) == len(board.pieces(t, chess.BLACK))
               for t in (chess.PAWN, chess.KNIGHT, chess.BISHOP, chess.ROOK, chess.QUEEN))

def choose(board, pair):
    """Pair contains exact, same-depth root lines, in native rank order."""
    first, second = pair
    if board.is_check() or not same_material(board):
        return first["move"], "protected_position"
    if not (0 <= second["cp"] <= first["cp"] <= 50 and first["cp"]-second["cp"] <= 5):
        return first["move"], "not_equivalent"
    if board.move_stack:
        prev = board.copy(stack=True)
        last = prev.pop()
        if prev.is_capture(last):
            return first["move"], "tactical_continuation"
    exchange, alternative = chess.Move.from_uci(first["move"]), chess.Move.from_uci(second["move"])
    pt = board.piece_type_at(exchange.from_square)
    if (pt not in (chess.KNIGHT, chess.BISHOP, chess.ROOK)
            or board.piece_type_at(exchange.to_square) != pt
            or not board.is_capture(exchange) or board.gives_check(exchange)
            or board.is_capture(alternative) or alternative.promotion
            or board.gives_check(alternative) or board.is_castling(alternative)):
        return first["move"], "not_routine_exchange_vs_quiet"
    if len(first["pv"]) < 2:
        return first["move"], "no_recapture_evidence"
    after = board.copy(stack=False)
    after.push(exchange)
    reply = chess.Move.from_uci(first["pv"][1])
    if (reply not in after.legal_moves or not after.is_capture(reply)
            or reply.to_square != exchange.to_square or reply.promotion
            or after.piece_type_at(reply.from_square) == chess.KING or after.gives_check(reply)):
        return first["move"], "uncertain_exchange"
    return second["move"], "preserve_material_within_5cp"
