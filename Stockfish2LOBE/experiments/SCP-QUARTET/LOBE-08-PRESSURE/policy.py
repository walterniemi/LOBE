"""LOBE-08: opponent best/second-best reply gap; no complexity or exchange bias."""

def eligible(board, pair):
    first, second = pair
    return (not board.is_check()
            and 0 <= second["cp"] <= first["cp"] <= 50
            and first["cp"] - second["cp"] <= 5)

def choose(root_pair, replies):
    """Two candidate-specific pairs of exact opponent-perspective evaluations."""
    leader, alternate = root_pair
    if len(replies) != 2 or any(x is None for x in replies):
        return leader["move"], "missing_reply_evidence", None
    if replies[0][0]["depth"] != replies[1][0]["depth"]:
        return leader["move"], "incomparable_reply_depths", None
    # Child score is from opponent's perspective; compare its negation to root.
    if any(abs(-pair[0]["cp"]-root["cp"]) > 35 for root,pair in zip(root_pair,replies)):
        return leader["move"], "root_child_disagreement", None
    gaps = [p[0]["cp"] - p[1]["cp"] for p in replies]
    if min(gaps) < 0:
        return leader["move"], "unordered_reply_scores", gaps
    if gaps[1] >= gaps[0] + 25:
        return alternate["move"], "larger_opponent_reply_gap", gaps
    return leader["move"], "insufficient_pressure_difference", gaps
