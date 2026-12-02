"""Offline search-memory replacement simulation, not a Stockfish TT.

Entries are heuristic hints only; no alpha-beta bound reuse. Full history and
model identity must be provided by caller. Equal slot count is NOT necessarily
equal bytes; use explicit entry sizes for memory-budget comparisons.
"""
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class Key:
    position: str
    history: tuple[str,...]
    model_id: str
    config_id: str


@dataclass(frozen=True)
class Hint:
    key: Key
    move: str
    depth: int
    generation: int
    byte_count: int
    expected_reuse: float
    saved_cost: float

    def __post_init__(self):
        if self.depth<0 or self.generation<0 or self.byte_count<=0:
            raise ValueError("invalid metadata")
        if not isfinite(self.expected_reuse) or not 0<=self.expected_reuse<=1 or not isfinite(self.saved_cost) or self.saved_cost<0:
            raise ValueError("invalid value estimate")


class Cache:
    """Fully associative reference, not a realistic cache-line layout.
    Store only suggestions that still require legal-move validation.
    """
    def __init__(self, byte_budget, policy="depth_age"):
        if byte_budget<=0 or policy not in ("depth_age","expected_value"):
            raise ValueError("invalid cache settings")
        self.byte_budget=byte_budget
        self.policy=policy
        self.entries={}
        self.bytes_used=0
        self.hits=self.misses=self.evictions=0

    def priority(self, entry, generation):
        age=max(0,generation-entry.generation)
        if self.policy=="depth_age":
            return entry.depth-2*age
        return entry.expected_reuse*entry.saved_cost/(entry.byte_count*(1+age))

    def get(self, key):
        entry=self.entries.get(key)
        if entry is None: self.misses+=1
        else: self.hits+=1
        return entry

    def put(self, entry, generation):
        if entry.byte_count>self.byte_budget:
            return False
        old=self.entries.get(entry.key)
        # Admission and replacement evaluated before mutating the cache.
        if old and self.priority(old,generation)>self.priority(entry,generation):
            return False
        required=self.bytes_used-(old.byte_count if old else 0)+entry.byte_count-self.byte_budget
        candidates=sorted((e for k,e in self.entries.items() if k!=entry.key),
                          key=lambda e:self.priority(e,generation))
        victims=[]
        for victim in candidates:
            if required<=0:
                break
            if self.priority(victim,generation)>self.priority(entry,generation):
                return False
            victims.append(victim)
            required-=victim.byte_count
        if required>0:
            return False
        if old:
            del self.entries[old.key]
            self.bytes_used-=old.byte_count
        for victim in victims:
            del self.entries[victim.key]
            self.bytes_used-=victim.byte_count
            self.evictions+=1
        self.entries[entry.key]=entry
        self.bytes_used+=entry.byte_count
        return True

    def report(self):
        return {"policy":self.policy,"entries":len(self.entries),
                "logical_bytes":self.bytes_used,"budget":self.byte_budget,
                "hits":self.hits,"misses":self.misses,"evictions":self.evictions,
                "note":"logical entry bytes only; excludes Python overhead"}
