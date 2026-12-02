"""E050-ADAPTER-001 — read-only archive bridge (draft, untested).

Read completed E050 checkpoints; preserve actual costs and missing grades.
No engine launch, training, extraction, writes or automatic qualification.
D30 regrets alone are NOT qualified D26/28/30 preferences.
Python 3.10+, standard library only until as_outcome() is explicitly called.
"""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from math import isfinite
import json
import zipfile

ARMS = ("free", "restart", "opportunity")
DEPTHS = ("26", "28", "30")


def digest(raw):
    return sha256(raw).hexdigest()


def canonical_hash(value):
    return digest(json.dumps(value, sort_keys=True, separators=(",", ":"),
                             allow_nan=False).encode("utf8"))


def file_hash(path):
    h = sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def exact_cp(report, move):
    if (report.get("move") != move or not report.get("score_reported")
            or report.get("lowerbound") or report.get("upperbound")
            or report.get("mate") is not None or type(report.get("cp")) is not int):
        return None
    return report["cp"]


def stable_difference(pairs, margin):
    if type(margin) is not int or margin <= 0:
        raise ValueError("positive integer margin required")
    if any(a is None or b is None for a,b in pairs):
        return None
    gaps = [b-a for a,b in pairs]
    return gaps[-1] if gaps and (min(gaps)>=margin or max(gaps)<=-margin) else None


@dataclass(frozen=True)
class Archive:
    manifest: dict
    manifest_sha256: str
    corpus_sha256: str
    records: tuple
    missing_indices: tuple


def load_archive(path, *, prefix="", expected_manifest_sha256=None):
    """Directory or ZIP with explicit member prefix; no file extraction.
    A matching manifest hash pins bytes, not authenticity of prior searches.
    Partial archives retain all missing root indices.
    """
    path = Path(path)
    if path.is_dir():
        if prefix:
            raise ValueError("prefix is only for ZIP archives")
        read = lambda name: (path/name).read_bytes()
        return _load(read, expected_manifest_sha256)
    with zipfile.ZipFile(path) as z:
        if len(z.namelist()) != len(set(z.namelist())):
            raise ValueError("duplicate archive members")
        base = prefix.rstrip("/") + "/" if prefix else ""
        return _load(lambda name: z.read(base+name), expected_manifest_sha256)


def _load(read, expected):
    raw = read("manifest.json")
    h = digest(raw)
    if expected is not None and h != expected:
        raise ValueError("manifest hash mismatch")
    meta = json.loads(raw)
    if meta.get("schema") != "e050-opportunity-v1":
        raise ValueError("unsupported E050 schema")
    if meta.get("budgets") != {"total":100000,"pilot":25000,"forced_each":37500}:
        raise ValueError("unsupported budget schedule")
    rows = meta["corpus"]
    if not rows or len({r["id"] for r in rows}) != len(rows):
        raise ValueError("duplicate or empty corpus")
    records, missing = [], []
    for i,row in enumerate(rows):
        try:
            raw_record = read(f"root-{i:03}.json")
        except (FileNotFoundError, KeyError):
            missing.append(i)
            continue
        r = json.loads(raw_record)
        if r["position"] != row or set(r["arms"]) != set(ARMS):
            raise ValueError(f"root/arm mismatch: {i}")
        for a in r["arms"].values():
            if (not isinstance(a["move"],str) or not a["move"]
                    or type(a["nodes"]) is not int or a["nodes"] < 0
                    or not isfinite(a["elapsed_seconds"]) or a["elapsed_seconds"] < 0):
                raise ValueError(f"invalid arm metadata: {i}")
        records.append(r)
    return Archive(meta,h,canonical_hash(rows),tuple(records),tuple(missing))


@dataclass(frozen=True)
class Comparison:
    baseline: str
    intervention: str
    same_move: bool
    provisional_gap_cp: int | None
    archived_d30_gap_cp: int | None
    stable_deep_gap_cp: int | None
    deep_baseline_cp: int | None
    deep_intervention_cp: int | None
    evidence_status: str


def compare(record, baseline="restart", intervention="opportunity", *,
            audit_group=None, margin=25):
    """Signed gain = intervention - baseline, root side-to-move perspective.
    audit_group must originate from a separately verified N003 source archive.
    Stable deep means the N003 audit rule, NOT established ground truth.
    Same-move equality is a decision identity, not an independent label.
    """
    if baseline not in ARMS or intervention not in ARMS or baseline==intervention:
        raise ValueError("invalid arm comparison")
    a,b = (record["arms"][k]["move"] for k in (baseline,intervention))
    if a==b:
        return Comparison(baseline,intervention,True,None,None,None,None,None,"same_move")
    grades = record.get("provisional_teacher",{}).get("forced",{})
    provisional = stable_difference([
        (exact_cp(grades.get(a,{}).get(t,{}),a),
         exact_cp(grades.get(b,{}).get(t,{}),b))
        for t in ("200000","1000000")],margin)
    audit = record.get("archived_audit",{})
    x,y = audit.get(baseline),audit.get(intervention)
    archived = x-y if type(x) is int and type(y) is int else None
    deep_gap = va = vb = None
    if audit_group is not None:
        if audit_group.get("root") != record["position"]:
            raise ValueError("deep audit root/history mismatch")
        forced = audit_group.get("deep",{}).get("forced",{})
        def checkpoint(move, depth):
            c = forced.get(move,{}).get("checkpoints",{}).get(depth,{})
            r = c.get("report",{})
            if (c.get("status")!="cp" or r.get("lowerbound") or r.get("upperbound")
                    or r.get("mate") is not None or type(r.get("cp")) is not int):
                return None
            return r["cp"]
        pairs = [(checkpoint(a,d),checkpoint(b,d)) for d in DEPTHS]
        deep_gap = stable_difference(pairs,margin)
        if deep_gap is not None:
            va,vb = pairs[-1]
    status = ("stable_deep_audit" if deep_gap is not None else
              "archived_d30_only" if archived is not None else
              "provisional_only" if provisional is not None else "unresolved")
    return Comparison(baseline,intervention,False,provisional,archived,deep_gap,va,vb,status)


def verified_source_groups(archive, source_zip):
    """Verify original N003 archive against E050 source hash.
    Return only matching raw audit groups, without promoting them to holdout.
    """
    if file_hash(source_zip)!=archive.manifest["source_sha256"]:
        raise ValueError("N003 source archive hash mismatch")
    with zipfile.ZipFile(source_zip) as z:
        names=z.namelist()
        if len(names)!=len(set(names)):
            raise ValueError("duplicate source archive members")
        raw=z.read("n003-corpus/roots.jsonl")
        m=json.loads(z.read("n003-study-v2/manifest.json"))
        if (m.get("schema")!="n003-calibration-v2"
                or m.get("roots_sha256")!=digest(raw)
                or m.get("small_sha256")!=archive.manifest["small_sha256"]):
            raise ValueError("incompatible N003 source manifest")
        roots=[json.loads(line) for line in raw.splitlines() if line.strip()]
        selected={r["position"]["id"]:r["position"] for r in archive.records}
        groups={}
        for i,row in enumerate(roots):
            if selected.get(row["id"])!=row or not row.get("deep_audit"):
                continue
            member=f"n003-study-v2/group-{i:03}.json"
            if member not in names:
                continue
            g=json.loads(z.read(member))
            if g.get("root")!=row:
                raise ValueError("source group root mismatch")
            groups[row["id"]]=g
        return groups


def as_outcome(archive, record, identity, *, source_groups=None,
               baseline="restart", intervention="opportunity", margin=25):
    """Bridge to VOC Outcome; only stable raw deep evidence supplies CP values.
    Identity is caller-issued, including verified net/config and lineage hashes.
    E050 observed-development cannot be promoted to calibration or holdout.
    Missing and provisional scores stay None; same-move decisions have zero gain.
    Source groups should come from verified_source_groups().
    """
    from .voc001 import Outcome
    if record not in archive.records or identity.root_id!=str(record["position"]["id"]):
        raise ValueError("record/root identity mismatch")
    if (identity.corpus_sha256!=archive.corpus_sha256
            or identity.engine_sha256!=archive.manifest["small_sha256"]):
        raise ValueError("identity hash mismatch")
    if archive.manifest.get("cohort")=="observed-development" and identity.split!="development":
        raise ValueError("observed-development cannot become confirmation")
    groups = source_groups or {}
    c = compare(record,baseline,intervention,
                audit_group=groups.get(record["position"]["id"]),margin=margin)
    a,b = record["arms"][baseline],record["arms"][intervention]
    outcome=Outcome(identity,a["move"],b["move"],c.deep_baseline_cp,
                    c.deep_intervention_cp,a["nodes"],b["nodes"],
                    a["elapsed_seconds"],b["elapsed_seconds"],
                    archive.manifest["budgets"]["total"],"root_cp")
    return c,outcome
