"""HPC-001: caller-controlled microbenchmark helpers.

Nothing runs on import. Python timing is not native NNUE or mobile performance.
Caller owns warmup, repetitions, CPU affinity, system load and thermal controls.
"""
from dataclasses import dataclass
from time import perf_counter_ns
from statistics import median
import platform
import sys
from math import ceil


@dataclass(frozen=True)
class Workload:
    name: str
    calls_per_sample: int
    samples: int
    warmup_calls: int = 0

    def __post_init__(self):
        if min(self.calls_per_sample,self.samples)<=0 or self.warmup_calls<0:
            raise ValueError("invalid workload")


def measure(function, workload):
    """Measure one callable; function controls its state and outputs.
    Explicitly opt in by calling this function. Does not create threads/processes.
    """
    for _ in range(workload.warmup_calls):
        function()
    durations=[]
    for _ in range(workload.samples):
        start=perf_counter_ns()
        for _ in range(workload.calls_per_sample):
            function()
        durations.append((perf_counter_ns()-start)/workload.calls_per_sample)
    ordered=sorted(durations)
    return {"name":workload.name,"ns_per_call":durations,
            "median_ns":median(durations),
            "p95_ns":ordered[max(0,ceil(.95*len(ordered))-1)],
            "min_ns":min(durations),"max_ns":max(durations),
            "calls_per_sample":workload.calls_per_sample,"samples":workload.samples,
            "warmup_calls":workload.warmup_calls,"python":sys.version,
            "platform":platform.platform(),"machine":platform.machine(),
            "clock":"perf_counter_ns",
            "limitations":"Python loop/dispatch included; no cache/cycle/energy counters"}


def signed_range(bits):
    if type(bits) is not int or bits<2:
        raise ValueError("invalid signed width")
    return -(1<<(bits-1)),(1<<(bits-1))-1


def checked_dot(a,b,bits=64):
    """Scalar native-port oracle: reject any intermediate outside signed width."""
    a,b=tuple(a),tuple(b)
    if len(a)!=len(b) or any(type(v) is not int for v in a+b):
        raise ValueError("equal integer vectors required")
    lo,hi=signed_range(bits)
    total=0
    for x,y in zip(a,b):
        if not lo<=x<=hi or not lo<=y<=hi:
            raise OverflowError("input width exceeded")
        product=x*y
        if not lo<=product<=hi:
            raise OverflowError("product width exceeded")
        total+=product
        if not lo<=total<=hi:
            raise OverflowError("accumulator width exceeded")
    return total


def cache_lines(offset, byte_count, line_bytes=64):
    """Number of lines touched by a contiguous region; not actual cache misses."""
    if offset<0 or byte_count<0 or line_bytes<=0:
        raise ValueError("invalid range")
    return (offset+byte_count-1)//line_bytes-offset//line_bytes+1 if byte_count else 0
