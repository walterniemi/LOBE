"""ISA-Q-001: exact-rational quantization and native-width audit (DRAFT).

For E=sum_{i<j,k} w[k]*phi[i,k]*phi[j,k], quantize embeddings
and signed readout with common positive integer scales F and W.
The integer score has denominator F**2*W. No clipping or wraparound.
All bounds refer to the decimal-rational interpretation of input values,
not floating-point execution error. Python big integers/Fraction are oracles,
not a proposed hot-path implementation.

No fit, test, benchmark, engine launch or file write on import.
"""
from dataclasses import dataclass
from fractions import Fraction
from itertools import combinations
from math import isfinite
from .isa001 import ISA
from .fixedpoint import checked, round_div_even, signed_bounds


def rational(value):
    """Freeze decimal representation, including numpy scalars via str()."""
    if isinstance(value,bool):
        raise TypeError("boolean is not a model parameter")
    if isinstance(value,Fraction):
        return value
    return Fraction(str(value))


def parameters(embeddings, weights):
    phi=tuple(tuple(rational(v) for v in row) for row in embeddings)
    w=tuple(rational(v) for v in weights)
    if not phi or not w or any(len(row)!=len(w) for row in phi):
        raise ValueError("nonempty rectangular model required")
    return phi,w


def positive_integer(value, name):
    if type(value) is not int or value<=0:
        raise ValueError(name+" must be a positive integer")
    return value


def encode(value,scale,bits):
    a=value*scale
    return checked(round_div_even(a.numerator,a.denominator),bits)


@dataclass(frozen=True)
class Precision:
    feature_scale: int
    weight_scale: int
    feature_bits: int=8
    weight_bits: int=16
    projection_bits: int=32
    correction_bits: int=64
    arithmetic_bits: int=64
    output_bits: int=32
    output_scale: int=1

    def __post_init__(self):
        for name in ("feature_scale","weight_scale","output_scale"):
            positive_integer(getattr(self,name),name)
        for name in ("feature_bits","weight_bits","projection_bits",
                     "correction_bits","arithmetic_bits","output_bits"):
            signed_bounds(getattr(self,name))

    @property
    def denominator(self):
        return self.feature_scale**2*self.weight_scale


@dataclass(frozen=True)
class QuantizedISA:
    original: tuple
    original_weights: tuple
    integer: ISA
    precision: Precision

    def reference(self,ids):
        ids=self.integer.checked(ids)
        return sum((w*self.original[i][k]*self.original[j][k]
                    for i,j in combinations(ids,2)
                    for k,w in enumerate(self.original_weights)),Fraction(0))

    def decoded(self,ids):
        return Fraction(self.integer.state(ids).score(),self.precision.denominator)

    def native_output(self,ids):
        """Checked scalar evaluation in units 1/output_scale.
        Explicitly checks the weighted-square intermediate before summing.
        Uses a conservative full-model audit for every prospective native path.
        """
        if not self.width_report()["safe"]:
            raise OverflowError("native width proof failed")
        p=self.precision
        state=self.integer.state(ids)
        total=0
        for w,z in zip(self.integer.weights,state.z):
            checked(z,p.projection_bits)
            square=checked(z*z,p.arithmetic_bits)
            term=checked(w*square,p.arithmetic_bits)
            total=checked(total+term,p.arithmetic_bits)
        checked(state.D,p.correction_bits)
        numerator=checked(total-state.D,p.arithmetic_bits)
        if numerator%2:
            raise ArithmeticError("non-even ISA numerator")
        scaled=checked((numerator//2)*p.output_scale,p.arithmetic_bits)
        return checked(round_div_even(scaled,p.denominator),p.output_bits)

    def width_report(self):
        """Channelwise bounds for ALL multisets of <=max_active occurrences.

        Covers remove-before-add updates, correction-table construction,
        prefix sums, signed weighted squares, subtraction and final rescale.
        This is a sufficient bound; failure does not prove overflow occurs.
        Assumes widening BEFORE multiplication, subtraction rather than
        negating minimum signed operands, and safe quotient/remainder rounding.
        """
        p=self.precision
        s=self.integer.max_active
        r=self.integer.rank
        q=[max(abs(row[k]) for row in self.integer.embeddings) for k in range(r)]
        W=list(map(abs,self.integer.weights))
        feature_corr=sum(w*v*v for w,v in zip(W,q))
        weighted_square=sum(w*(s*v)**2 for w,v in zip(W,q))
        scalar_corr=s*feature_corr
        final=s*max(0,s-1)*feature_corr//2
        bounds={
            "feature":(max(q),p.feature_bits),
            "weight":(max(W),p.weight_bits),
            "projection":(s*max(q),p.projection_bits),
            "feature_square":(max(q)**2,p.arithmetic_bits),
            "feature_correction_prefix":(feature_corr,p.arithmetic_bits),
            "feature_correction_storage":(feature_corr,p.correction_bits),
            "correction_accumulator":(scalar_corr,p.correction_bits),
            "correction_widened":(scalar_corr,p.arithmetic_bits),
            "projection_square":((s*max(q))**2,p.arithmetic_bits),
            "weighted_square_prefix":(weighted_square,p.arithmetic_bits),
            "numerator":(weighted_square+scalar_corr,p.arithmetic_bits),
            "rescale_product":(final*p.output_scale,p.arithmetic_bits),
            "denominator":(p.denominator,p.arithmetic_bits),
            "output_scale":(p.output_scale,p.arithmetic_bits),
            "rounded_output":(round_div_even(final*p.output_scale,p.denominator),p.output_bits),
        }
        report={name:{"bound":bound,"bits":bits,
                      "required_bits":max(2,bound.bit_length()+1),
                      "fits":bound<=signed_bounds(bits)[1]}
                for name,(bound,bits) in bounds.items()}
        return {"safe":all(v["fits"] for v in report.values()),"stages":report,
                "assumptions":"symmetric magnitude bounds; safe widening and rounding required"}

    def global_error_bound(self):
        """All active sets, including repeats, before output rounding.

        For a,b,w and decoded values a+da,b+db,w+dw:
        |error| <= |dw|*|a+da|*|b+db|
                  + |w|*(|a|*|db|+|b|*|da|+|da*db|).
        Use actual channel maxima, not just nominal half-steps.
        """
        F,W=self.precision.feature_scale,self.precision.weight_scale
        total=Fraction(0)
        for k,w in enumerate(self.original_weights):
            a=max(abs(row[k]) for row in self.original)
            aq=max(Fraction(abs(row[k]),F) for row in self.integer.embeddings)
            e=max(abs(Fraction(q[k],F)-v[k])
                  for q,v in zip(self.integer.embeddings,self.original))
            ew=abs(Fraction(self.integer.weights[k],W)-w)
            total+=ew*aq*aq+abs(w)*(2*a*e+e*e)
        s=self.integer.max_active
        return total*(s*max(0,s-1)//2)

    def position_error_bound(self,ids):
        """Tighter per-position exact bound, O(active_count*rank).

        Pair sums of nonnegative magnitudes use the same ISA identity.
        For cross products a_i e_j + a_j e_i, sum_i a_i * sum_j e_j
        minus the diagonal. Repeated feature IDs are distinct occurrences.
        """
        ids=self.integer.checked(ids)
        F,W=self.precision.feature_scale,self.precision.weight_scale
        def pairs(v):
            return (sum(v)**2-sum(x*x for x in v))/2
        total=Fraction(0)
        for k,w in enumerate(self.original_weights):
            a=[abs(self.original[i][k]) for i in ids]
            aq=[Fraction(abs(self.integer.embeddings[i][k]),F) for i in ids]
            e=[abs(Fraction(self.integer.embeddings[i][k],F)-self.original[i][k]) for i in ids]
            ew=abs(Fraction(self.integer.weights[k],W)-w)
            cross=sum(a)*sum(e)-sum(x*y for x,y in zip(a,e))
            if ids:
                total+=ew*pairs(aq)+abs(w)*(cross+pairs(e))
        return total

    def logical_storage(self):
        """Packed logical bytes; excludes padding, history and cache effects."""
        p=self.precision
        n,r=len(self.integer.embeddings),self.integer.rank
        byte=lambda bits:(bits+7)//8
        return {"embedding_bytes":n*r*byte(p.feature_bits),
                "readout_bytes":r*byte(p.weight_bits),
                "correction_table_bytes":n*byte(p.correction_bits),
                "scalar_state_bytes":r*byte(p.projection_bits)+byte(p.correction_bits),
                "dual_state_bytes":r*(byte(p.projection_bits)+byte(p.correction_bits))}


def export(embeddings,weights,precision,*,max_active=32,require_safe=True):
    """Quantize with exact nearest-even and no saturation.
    Refuse globally unsafe native layouts by default.
    """
    phi,w=parameters(embeddings,weights)
    p=precision
    model=ISA(tuple(tuple(encode(v,p.feature_scale,p.feature_bits) for v in row)
                    for row in phi),
              tuple(encode(v,p.weight_scale,p.weight_bits) for v in w),max_active)
    q=QuantizedISA(phi,w,model,p)
    if require_safe and not q.width_report()["safe"]:
        failed=[k for k,v in q.width_report()["stages"].items() if not v["fits"]]
        raise OverflowError("unsafe native widths: "+", ".join(failed))
    return q


def certified_order(model,a,b,*,include_output_rounding=True):
    """Sufficient certificate that quantization preserves original ranking.
    Not a chess-strength certificate; a missing certificate is inconclusive.
    Compare decoded score gap against both exact error bounds.
    """
    a,b=tuple(a),tuple(b)
    ea,eb=model.position_error_bound(a),model.position_error_bound(b)
    if include_output_rounding:
        p=model.precision
        gap=Fraction(model.native_output(a)-model.native_output(b),p.output_scale)
        uncertainty=ea+eb+Fraction(1,p.output_scale)
    else:
        gap=model.decoded(a)-model.decoded(b)
        uncertainty=ea+eb
    direction=1 if gap>uncertainty else -1 if gap<-uncertainty else None
    return {"direction":direction,"decoded_gap":gap,"uncertainty":uncertainty}


def audit_positions(model,feature_sets):
    """Explicitly called, exact rational oracle for caller-selected positions.
    Fractions are returned intentionally: convert to strings for JSON.
    No automatic fitting, sweeps, benchmarks, or tests.
    """
    n=0
    absolute=Fraction(0)
    maximum=Fraction(0)
    max_bound=Fraction(0)
    for ids in feature_sets:
        ids=tuple(ids)
        ref=model.reference(ids)
        decoded=model.decoded(ids)
        err=abs(ref-decoded)
        bound=model.position_error_bound(ids)
        if err>bound:
            raise ArithmeticError("quantization bound violated")
        n+=1
        absolute+=err
        maximum=max(maximum,err)
        max_bound=max(max_bound,bound)
    return {"positions":n,"mean_absolute_error":absolute/n if n else None,
            "max_absolute_error":maximum if n else None,
            "max_position_bound":max_bound if n else None,
            "global_bound":model.global_error_bound(),
            "native_widths":model.width_report(),"logical_bytes":model.logical_storage()}


def gauge_balance(embeddings,weights,powers):
    """Exact representational control: phi'_k=2**p_k phi_k,
    w'_k=2**(-2*p_k) w_k. The real pairwise model is unchanged.
    Gauge choices alter quantization error and width pressure.
    Choose powers on development data only; no search performed here.
    """
    phi,w=parameters(embeddings,weights)
    powers=tuple(powers)
    if len(powers)!=len(w) or any(type(v) is not int or abs(v)>64 for v in powers):
        raise ValueError("one integer power in [-64,64] per channel")
    scales=tuple(Fraction(2)**v for v in powers)
    return (tuple(tuple(v*a for v,a in zip(row,scales)) for row in phi),
            tuple(v/(a*a) for v,a in zip(w,scales)))
