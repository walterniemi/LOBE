"""Checked fixed-point arithmetic for prospective native ports.

No implicit wraparound or saturation. Python ints are an exact reference;
these checks specify the native intermediate widths to be proved.
"""
from dataclasses import dataclass
from math import isfinite
from fractions import Fraction


def signed_bounds(bits):
    if type(bits) is not int or bits<2:
        raise ValueError("signed integer width >=2 required")
    return -(1<<(bits-1)),(1<<(bits-1))-1


def checked(value,bits):
    if type(value) is not int:
        raise TypeError("integer required")
    lo,hi=signed_bounds(bits)
    if not lo<=value<=hi:
        raise OverflowError(f"{value} exceeds signed {bits}-bit range")
    return value


def round_div_even(n,d):
    """Symmetric nearest-even integer quotient, including negative ties."""
    if type(n) is not int or type(d) is not int or d<=0:
        raise ValueError("integer numerator and positive denominator required")
    # Python abs is unbounded. Native ports must use unsigned magnitude
    # or widened arithmetic for the minimum signed numerator.
    q,r=divmod(abs(n),d)
    # Avoid doubling a remainder that may be near the signed limit.
    if r>d-r or (r==d-r and q%2):
        q+=1
    return -q if n<0 else q


def rescale(value, numerator, denominator, *, intermediate_bits=64, output_bits=32):
    """Checked rational scale conversion with one final rounding."""
    checked(value,intermediate_bits)
    checked(numerator,intermediate_bits)
    if type(denominator) is not int or denominator<=0:
        raise ValueError("positive integer denominator required")
    checked(denominator,intermediate_bits)
    return checked(round_div_even(checked(value*numerator,intermediate_bits),denominator),output_bits)


def quantize(value,scale,bits):
    if isinstance(value,bool) or isinstance(scale,bool):
        raise TypeError("boolean is not a numerical parameter")
    try:
        v,s=Fraction(str(value)),Fraction(str(scale))
    except (ValueError,ZeroDivisionError,TypeError) as exc:
        raise ValueError("finite numeric value and scale required") from exc
    if s<=0:
        raise ValueError("positive scale required")
    exact=v*s
    return checked(round_div_even(exact.numerator,exact.denominator),bits)


@dataclass(frozen=True)
class LinearQ:
    """Integer affine model; output is stored in units of 1/output_scale.
    features are quantized with feature_scale, weights with weight_scale.
    Bias is stored at the product scale before the final rescale.
    All scales are positive integers.
    """
    weights: tuple[int,...]
    bias: int
    feature_scale: int
    weight_scale: int
    output_scale: int
    feature_bits: int=16
    weight_bits: int=16
    accumulator_bits: int=64
    output_bits: int=32

    def __post_init__(self):
        if any(type(s) is not int or s<=0 for s in (
                self.feature_scale,self.weight_scale,self.output_scale)):
            raise ValueError("integer scales required")
        for bits in (self.feature_bits,self.weight_bits,self.accumulator_bits,self.output_bits):
            signed_bounds(bits)
        checked(self.output_scale,self.accumulator_bits)
        checked(self.feature_scale*self.weight_scale,self.accumulator_bits)
        object.__setattr__(self,"weights",tuple(self.weights))
        for w in self.weights:
            checked(w,self.weight_bits)
        checked(self.bias,self.accumulator_bits)

    @classmethod
    def from_float(cls,weights,bias,*,feature_scale=256,weight_scale=256,
                   output_scale=256,feature_bits=16,weight_bits=16,
                   accumulator_bits=64,output_bits=32):
        if any(type(s) is not int or s<=0 for s in (feature_scale,weight_scale,output_scale)):
            raise ValueError("positive integer scales required")
        return cls(tuple(quantize(w,weight_scale,weight_bits) for w in weights),
                   quantize(bias,feature_scale*weight_scale,accumulator_bits),
                   feature_scale,weight_scale,output_scale,feature_bits,
                   weight_bits,accumulator_bits,output_bits)

    def encode(self,features):
        return tuple(quantize(x,self.feature_scale,self.feature_bits) for x in features)

    def evaluate(self,encoded):
        if len(encoded)!=len(self.weights):
            raise ValueError("feature dimension mismatch")
        total=self.bias
        for x,w in zip(encoded,self.weights):
            checked(x,self.feature_bits)
            total=checked(total+checked(x*w,self.accumulator_bits),self.accumulator_bits)
        return rescale(total,self.output_scale,self.feature_scale*self.weight_scale,
                       intermediate_bits=self.accumulator_bits,output_bits=self.output_bits)

    def bounds(self,feature_magnitudes):
        """Sufficient symmetric bounds for encoded feature magnitudes.

        Cover individual products, every prefix sum, scale/divisor operands,
        rescale product and rounded output. Native rounding still needs
        safe magnitude handling for minimum signed values.
        """
        if len(feature_magnitudes)!=len(self.weights):
            raise ValueError("feature dimension mismatch")
        for x in feature_magnitudes:
            if x<0: raise ValueError("negative magnitude")
            checked(x,self.feature_bits)
        total=abs(self.bias)+sum(abs(w)*x for w,x in zip(self.weights,feature_magnitudes))
        scaled=total*self.output_scale
        limit=signed_bounds(self.accumulator_bits)[1]
        denominator=self.feature_scale*self.weight_scale
        fits=dict(fits_accumulator=total<=limit,
                  fits_rescale_product=scaled<=limit,
                  fits_denominator=denominator<=limit,
                  fits_output_scale=self.output_scale<=limit,
                  fits_output=round_div_even(scaled,denominator)<=signed_bounds(self.output_bits)[1])
        return dict(accumulator_bound=total,scaled_numerator_bound=scaled,
                    denominator=denominator,safe=all(fits.values()),**fits)


def quantization_error_bound(weights,features,feature_scale,weight_scale):
    """Bound on dot product error before bias and final output rounding.
    Assumes no clipping and nearest rounding for both operands.
    Returns an exact Fraction under decimal-rational input semantics.
    """
    w,x=tuple(weights),tuple(features)
    if len(w)!=len(x) or feature_scale<=0 or weight_scale<=0:
        raise ValueError("invalid scales or dimensions")
    if not all(isfinite(float(v)) for v in w+x+(feature_scale,weight_scale)):
        raise ValueError("nonfinite input")
    # Exact decimal-rational bound; no floating underflow or round-down.
    ex=Fraction(1,2)/Fraction(str(feature_scale))
    ew=Fraction(1,2)/Fraction(str(weight_scale))
    return sum((abs(Fraction(str(a)))*ex+abs(Fraction(str(b)))*ew+ex*ew
                for a,b in zip(w,x)),Fraction(0))
