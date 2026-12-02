"""Pure Relay-Bastion match scheduling and resource contract."""
GAME_WORKERS = 6
REVIEW_WORKERS = 4
PAIRS = 30
VARIANT = 'RELAY-BASTION'


def mask_of(spec, minimum):
    ids = [int(x.strip()) for x in spec.split(',')]
    if len(ids) < minimum or len(set(ids)) != len(ids) or min(ids) < 0 or max(ids) >= 64:
        raise ValueError('Need at least %d distinct logical CPU indices, 0..63' % minimum)
    return sum(1 << i for i in ids)


def placement_for(game, review, allowed):
    if not game or not review:
        raise ValueError('Explicit game and review CPUs required')
    g, r = mask_of(game, GAME_WORKERS), mask_of(review, REVIEW_WORKERS)
    if g & r or (g | r) & ~allowed:
        raise ValueError('CPU assignments overlap or are outside allowed affinity')
    return dict(game_mask=g, review_mask=r, allowed_mask=allowed,
                game_workers=GAME_WORKERS, review_workers=REVIEW_WORKERS,
                physical_isolation_verified=False)


def schedule(openings, variants):
    if len(openings) != PAIRS or len(set(openings)) != PAIRS:
        raise ValueError('Need 30 distinct frozen opening roots')
    if tuple(variants) != (VARIANT,):
        raise ValueError('Wrong championship entrant')
    return [dict(id=f'{i:02d}-{VARIANT}-{color}', round=i, variant=VARIANT,
                 color=color, opening=opening)
            for i, opening in enumerate(openings, 1)
            for color in (('white', 'black') if i % 2 else ('black', 'white'))]


def probe_jobs(cpus, fens, with_reviews):
    if len(fens) != GAME_WORKERS or len(set(fens)) != GAME_WORKERS:
        raise ValueError('Need six distinct benchmark positions')
    jobs = [('game', i, cpus['game_mask'], fen) for i, fen in enumerate(fens)]
    if with_reviews:
        jobs += [('review', i, cpus['review_mask'], fen) for i, fen in enumerate(fens[:REVIEW_WORKERS])]
    return jobs


def should_stop_reviews(review_only, pending, active_games, stopped, game_failed):
    """No automatic review tail when games drain; explicit review-only may continue."""
    return stopped or game_failed or (not review_only and not pending and not active_games)
