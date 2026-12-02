"""COMP-001: activation-weighted factorization and integer export references.

NumPy only. Explicit function calls; no auto training or model modification.
Feature-frequency-weighted squared error is a proxy, not decision regret.
"""
from dataclasses import dataclass
import numpy as np


@dataclass
class Factorization:
    left: np.ndarray
    right: np.ndarray

    def reconstruct(self):
        return self.left@self.right

    @property
    def bytes(self):
        return self.left.nbytes+self.right.nbytes

    def accumulate(self, ids):
        """Sum selected feature rows, then project. Repeated IDs are occurrences."""
        ids=np.asarray(ids)
        if ids.size==0:
            return np.zeros(self.right.shape[1])
        if ids.ndim!=1 or ids.dtype.kind not in "iu" or np.any(ids<0) or np.any(ids>=len(self.left)):
            raise ValueError("invalid feature IDs")
        return self.left[ids].sum(axis=0)@self.right


def weighted_low_rank(matrix, frequency, rank, *, floor=1e-8):
    """Minimize row-frequency weighted Frobenius reconstruction error.
    Positive floor prevents arbitrary behavior for unobserved feature rows.
    This is an offline SVD; it is not an exact NNUE compression algorithm.
    """
    a=np.asarray(matrix,dtype=np.float64)
    f=np.asarray(frequency,dtype=np.float64)
    if a.ndim!=2 or f.shape!=(len(a),) or not 1<=rank<=min(a.shape):
        raise ValueError("invalid matrix/rank/frequency")
    if not np.all(np.isfinite(a)) or not np.all(np.isfinite(f)) or np.any(f<0) or floor<=0 or not np.isfinite(floor):
        raise ValueError("invalid weights")
    if f.sum()<=0:
        raise ValueError("no observed features")
    w=np.sqrt(np.maximum(f/f.sum(),floor))
    u,s,vt=np.linalg.svd(w[:,None]*a,full_matrices=False)
    # Split singular values symmetrically between factors.
    q=np.sqrt(s[:rank])
    return Factorization((u[:,:rank]*q)/w[:,None],q[:,None]*vt[:rank])


def quantize_symmetric(matrix, bits=8):
    """Per-tensor symmetric round-to-nearest; returns integer array and step."""
    a=np.asarray(matrix,dtype=float)
    if bits not in (8,16) or a.size==0 or not np.all(np.isfinite(a)):
        raise ValueError("invalid quantization input")
    limit=(1<<(bits-1))-1
    maxabs=float(np.max(np.abs(a)))
    step=maxabs/limit if maxabs else 1.
    if step==0 or not np.isfinite(step):
        raise ValueError("unrepresentable scale")
    q=np.rint(a/step)
    if np.max(abs(q))>limit:
        raise OverflowError("quantization out of range")
    return q.astype(np.int8 if bits==8 else np.int16),step


def reconstruction_report(original, approximation, frequency):
    a,b,f=np.asarray(original,float),np.asarray(approximation,float),np.asarray(frequency,float)
    if a.ndim!=2 or a.shape!=b.shape or f.shape!=(len(a),):
        raise ValueError("shape mismatch")
    if not all(np.all(np.isfinite(x)) for x in (a,b,f)) or np.any(f<0) or f.sum()<=0:
        raise ValueError("invalid input")
    err=a-b
    row_mse=np.mean(err*err,axis=1)
    return {"rmse":float(np.sqrt(np.mean(row_mse))),
            "activation_weighted_rmse":float(np.sqrt((f/f.sum())@row_mse)),
            "worst_absolute_error":float(np.max(np.abs(err))),
            "worst_row_rmse":float(np.sqrt(np.max(row_mse)))}


def sparse_accumulator_report(matrix, approximation, feature_sets):
    """Actual accumulated row errors on a caller-supplied independent corpus.
    Includes correlations/co-activation that per-row reconstruction misses.
    """
    a,b=np.asarray(matrix,float),np.asarray(approximation,float)
    if a.ndim!=2 or a.shape!=b.shape or not np.all(np.isfinite(a)) or not np.all(np.isfinite(b)):
        raise ValueError("invalid matrix")
    norms=[]
    for ids in feature_sets:
        ids=list(ids)
        if any(type(i) is not int or not 0<=i<len(a) for i in ids):
            raise ValueError("invalid feature IDs")
        diff=(a[ids]-b[ids]).sum(axis=0)
        norms.append(float(np.linalg.norm(diff)))
    return {"positions":len(norms),"mean_l2":float(np.mean(norms)) if norms else None,
            "max_l2":max(norms,default=None)}


def storage_report(features,width,rank,*,dense_bytes=2,factor_bytes=2,accumulator_bytes=4):
    if any(type(v) is not int or v<=0 for v in
           (features,width,rank,dense_bytes,factor_bytes,accumulator_bytes)):
        raise ValueError("positive integer sizes required")
    return {"dense_parameter_bytes":features*width*dense_bytes,
            "factored_parameter_bytes":rank*(features+width)*factor_bytes,
            "dense_accumulator_bytes":width*accumulator_bytes,
            "factored_accumulator_bytes":rank*accumulator_bytes,
            "readout_multiply_count":rank*width,
            "per_changed_feature_coordinates":rank,
            "note":"excludes scales, padding, cache traffic, refreshes and output buffers"}
