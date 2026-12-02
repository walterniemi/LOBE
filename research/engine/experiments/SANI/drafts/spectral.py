"""Fixed real harmonic controls for GEO/ISA.

Walsh characters over a 6-bit square index form an orthogonal basis, not
necessarily a useful chess geometry. Include spatial Fourier and ordinary
piece-square controls before attributing any benefit to a harmonic prior.
"""
from math import cos,sin,pi
from .isa001 import Delta
from collections import Counter


def walsh_character(square,frequency):
    if not 0<=square<64 or not 0<=frequency<64:
        raise ValueError("square/frequency outside 6-bit domain")
    return -1 if (square & frequency).bit_count()%2 else 1


def fwht(values):
    """Unnormalized exact Walsh-Hadamard transform, inverse is FWHT/N."""
    a=list(values)
    n=len(a)
    if not n or n&(n-1):
        raise ValueError("power-of-two length required")
    k=1
    while k<n:
        for i in range(0,n,2*k):
            for j in range(i,i+k):
                x,y=a[j],a[j+k]
                a[j],a[j+k]=x+y,x-y
        k*=2
    return a


def piece_walsh_table(frequencies):
    """768-row absolute piece-square table, separate channels per piece kind.
    No color/square symmetry tied beyond sharing the basis formula.
    Frequencies must be frozen before held-out validation.
    """
    f=tuple(frequencies)
    if not f or len(set(f))!=len(f) or any(type(v) is not int or not 0<=v<64 for v in f):
        raise ValueError("invalid frequencies")
    rows=[]
    for i in range(768):
        kind,square=divmod(i,64)
        row=[0]*(12*len(f))
        for j,v in enumerate(f):
            row[kind*len(f)+j]=walsh_character(square,v)
        rows.append(tuple(row))
    return tuple(rows)


def spatial_fourier_table(frequencies,scale=256):
    """Quantized cos/sin pairs on an 8x8 periodic grid.
    Periodicity is a modeling assumption, not a chess symmetry.
    """
    fs=tuple(tuple(f) for f in frequencies)
    if not fs or len(set(fs))!=len(fs) or scale<=0 or type(scale) is not int:
        raise ValueError("invalid basis")
    if any(len(f)!=2 or any(type(v) is not int or not 0<=v<8 for v in f) for f in fs):
        raise ValueError("invalid frequency pair")
    rows=[]
    for i in range(768):
        kind,square=divmod(i,64)
        file,rank=square%8,square//8
        row=[0]*(24*len(fs))
        for j,(u,v) in enumerate(fs):
            angle=2*pi*(u*file+v*rank)/8
            offset=2*(kind*len(fs)+j)
            row[offset]=round(scale*cos(angle))
            row[offset+1]=round(scale*sin(angle))
        rows.append(tuple(row))
    return tuple(rows)


class LinearProjection:
    """Exact additive reference, reusable as a cheap position embedding."""
    def __init__(self,table,ids=(),max_active=32):
        self.table=tuple(tuple(row) for row in table)
        if not self.table or not self.table[0] or any(
                len(r)!=len(self.table[0]) or any(type(v) is not int for v in r)
                for r in self.table):
            raise ValueError("rectangular integer table required")
        if type(max_active) is not int or max_active<0:
            raise ValueError("invalid capacity")
        self.max_active=max_active
        self.active=Counter()
        self.z=[0]*len(self.table[0])
        self.apply(Delta((),tuple(ids)))

    def apply(self,delta):
        rem,add=tuple(delta.removed),tuple(delta.added)
        if any(type(i) is not int or not 0<=i<len(self.table) for i in rem+add):
            raise ValueError("invalid feature")
        if Counter(rem)-self.active or sum(self.active.values())-len(rem)+len(add)>self.max_active:
            raise ValueError("invalid transition")
        for sign,ids in ((-1,rem),(1,add)):
            for i in ids:
                self.active[i]+=sign
                if not self.active[i]: del self.active[i]
                for k,v in enumerate(self.table[i]):
                    self.z[k]+=sign*v
        return Delta(add,rem)

    def verify(self):
        return self.z==[sum(self.table[i][k]*n for i,n in self.active.items())
                        for k in range(len(self.z))]


def complex_energy_real_equivalent(a,b,x):
    """For c=a+ib: |c^T x|^2 = (a^T x)^2+(b^T x)^2.
    Real signed weighting of several channels allows indefinite forms.
    """
    a,b,x=tuple(a),tuple(b),tuple(x)
    if len(a)!=len(b) or len(a)!=len(x):
        raise ValueError("dimension mismatch")
    return sum(u*v for u,v in zip(a,x))**2+sum(u*v for u,v in zip(b,x))**2
