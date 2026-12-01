"""LOBE-NX component interaction and resource Pareto accounting.

No automatic experiments. Use matched, common-scale independent outcomes.
"""
from itertools import combinations
from math import isfinite


def factorial_contrast(values, components):
    """Full-order inclusion/exclusion contrast; keys are frozenset of components."""
    names=tuple(components)
    if len(set(names))!=len(names):
        raise ValueError("duplicate components")
    total=0.
    for k in range(len(names)+1):
        for subset in combinations(names,k):
            v=values[frozenset(subset)]
            if not isfinite(v):
                raise ValueError("unresolved factorial cell")
            total+=(-1)**(len(names)-k)*v
    return total


def pareto_front(rows, *, maximize, minimize):
    """Return indices of nondominated complete rows. No hidden scalarization."""
    if not maximize and not minimize:
        raise ValueError("no objectives")
    keys=tuple(maximize)+tuple(minimize)
    if len(set(keys))!=len(keys):
        raise ValueError("duplicate objectives")
    vectors=[]
    for row in rows:
        v=tuple(float(row[k]) for k in keys)
        if not all(isfinite(x) for x in v):
            raise ValueError("unresolved objective")
        vectors.append(v[:len(maximize)]+tuple(-x for x in v[len(maximize):]))
    return [i for i,a in enumerate(vectors)
            if not any(j!=i and all(y>=x for x,y in zip(a,b)) and
                       any(y>x for x,y in zip(a,b)) for j,b in enumerate(vectors))]


def paired_interactions(records, components):
    """Each record is an independently matched full factorial block.
    Return raw contrasts; caller handles lineage/paired-opening uncertainty.
    """
    return [factorial_contrast(block,components) for block in records]
