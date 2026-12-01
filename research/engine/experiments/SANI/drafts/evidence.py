"""Versioned draft evidence interface. Explicit CP intervals, no mate coercion.

Adapters must validate archived provenance and align every score to the root
side to move before constructing records. Does not change N003/E050 schemas.
"""
from dataclasses import dataclass
from math import isfinite, inf
from typing import Literal


@dataclass(frozen=True)
class CPInterval:
    low: float
    high: float

    def __post_init__(self):
        if self.low>self.high or self.low!=self.low or self.high!=self.high:
            raise ValueError("invalid interval")
        if self.low==inf or self.high==-inf:
            raise ValueError("empty infinite endpoint")

    @classmethod
    def from_report(cls, cp, *, lower=False, upper=False, mate=None, root_aligned=False):
        if not root_aligned:
            raise ValueError("score perspective not established")
        if mate is not None or cp is None or lower and upper:
            return None
        if type(cp) is not int:
            raise ValueError("CP integer required")
        return cls(-inf if upper else cp, inf if lower else cp)

    def negate(self):
        return CPInterval(-self.high,-self.low)

    def difference(self, other):
        return CPInterval(self.low-other.high,self.high-other.low)

    def preference(self, other, margin=25):
        if not isfinite(margin) or margin<=0:
            raise ValueError("positive margin required")
        d = self.difference(other)
        return 1 if d.low>=margin else -1 if d.high<=-margin else None

    @property
    def exact(self):
        return isfinite(self.low) and self.low==self.high


@dataclass(frozen=True)
class Identity:
    root_id: str
    lineage: str
    split: Literal["development","calibration","holdout"]
    corpus_sha256: str
    engine_sha256: str
    net_sha256: str
    config_sha256: str

    def __post_init__(self):
        if not self.root_id or not self.lineage or self.split not in ("development","calibration","holdout"):
            raise ValueError("missing identity")
        for v in (self.corpus_sha256,self.engine_sha256,self.net_sha256,self.config_sha256):
            if len(v)!=64 or any(c not in "0123456789abcdef" for c in v):
                raise ValueError("lowercase SHA256 required")


def check_splits(records):
    """Prevent same lineage or root appearing in more than one split.
    Caller must also establish opening-family and transposition separation.
    """
    seen = {}
    for record in records:
        for key in (("root",record.root_id),("lineage",record.lineage)):
            old = seen.setdefault(key,record.split)
            if old!=record.split:
                raise ValueError("split leakage: "+str(key))


def require_development(records):
    check_splits(records)
    if any(row.split!="development" for row in records):
        raise ValueError("fit requires development only")
