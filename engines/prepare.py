"""OCTET native source construction (Python 3.10+, standard library + local Git).

Preview is read-only. --prepare explicitly materializes ONE native variant in a
new detached Stockfish worktree outside the LOBE checkout. No compiler, engine,
training, network downloads, package installs or tournament is launched.
Do not execute alongside other research jobs. A prepared source is not a
validated binary. Coefficient variations preserve the lineage's predicates.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys


HERE = Path(__file__).resolve().parent
REPO = HERE.parent
UPSTREAM = REPO / "research/engine/upstream/stockfish"
DEFAULT_OUT = REPO.parent / "LOBE-Arena/octet-sources"
WEIGHT_KEYS = ("promotion", "attack", "interaction")
WEIGHT_LINE = re.compile(
    rb"(?m)^(\+[ \t]*constexpr Qimo::Weights weights\{)"
    rb"(-?\d+),[ \t]*(-?\d+),[ \t]*(-?\d+)(\};[ \t]*\r?$)"
)
EXPECTED_FILES = {"src/movepick.cpp", "src/qimo.h"}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def git_blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()


def git(cwd, *args, timeout=30):
    result = subprocess.run(
        ["git", "-C", str(cwd), *map(str, args)],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout,
        check=False,
    )
    if result.returncode:
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError("Git failed: " + " ".join(map(str, args)) + ": " + detail)
    return result.stdout


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, value):
    # Exclusive creation avoids silently replacing a prior plan.
    with path.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(value, f, indent=2, sort_keys=True, allow_nan=False)
        f.write("\n")


def safe_name(value):
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", value):
        raise ValueError("invalid engine or variant name")
    return value


def load_registry():
    common = read_json(HERE / "common.json")
    roster = read_json(HERE / "roster.json")
    if common.get("schema") != "lobe-octet-v1" or roster.get("schema") != "lobe-octet-roster-v1":
        raise ValueError("unsupported OCTET registry")
    engines = {}
    for row in roster["engines"]:
        name = safe_name(row["folder"])
        if name in engines or row["configuration"] != name + "/engine.json":
            raise ValueError("duplicate or unexpected engine configuration")
        file = HERE / name / "engine.json"
        cfg = read_json(file)
        if (cfg.get("schema") != "lobe-octet-engine-v1" or
                cfg["id"] != row["id"] or cfg["name"] != row["name"] or
                cfg["initial"]["id"] != row["initial_variant"] or
                cfg["initial"]["upstream_commit"] != common["upstream_stockfish_commit"]):
            raise ValueError("engine registry mismatch: " + name)
        ids = [safe_name(v["id"]) for v in [cfg["initial"], *cfg["variations"]]]
        if len(set(ids)) != len(ids):
            raise ValueError("duplicate variant ID: " + name)
        engines[name] = (cfg, file)
    return common, engines


def weights(row):
    w = row.get("weights")
    if not isinstance(w, dict) or set(w) != set(WEIGHT_KEYS):
        raise ValueError("variant requires a separate native implementation or trained model")
    values = tuple(w[k] for k in WEIGHT_KEYS)
    # Conservative design guard: not a proof of native move-score width.
    if any(type(v) is not int or abs(v) > 4096 for v in values):
        raise ValueError("coefficient must be an integer in [-4096,4096]")
    return values


def patch_bytes(common, ref):
    p, sha = ref["path"], ref["git_blob_sha"]
    if (not re.fullmatch(r"research/engine/patches/[A-Za-z0-9_-]+\.patch", p)
            or not re.fullmatch(r"[0-9a-f]{40}", sha)):
        raise ValueError("invalid pinned patch identity")
    source = common["source_commit"]
    if not re.fullmatch(r"[0-9a-f]{40}", source):
        raise ValueError("source revision must be pinned")
    # Raw Git bytes avoid CRLF conversions in Windows checkouts.
    raw = git(REPO, "show", source + ":" + p)
    if git_blob(raw) != sha:
        raise ValueError("pinned patch blob mismatch: " + p)
    return raw


def patch_weights(raw):
    matches = list(WEIGHT_LINE.finditer(raw))
    if len(matches) != 1:
        raise ValueError("expected exactly one native weights line")
    return tuple(int(matches[0].group(k)) for k in (2, 3, 4))


def resolve(common, cfg, variant):
    initial = cfg["initial"]
    choices = {v["id"]: v for v in [initial, *cfg["variations"]]}
    if variant not in choices:
        raise ValueError("unknown variant: " + variant)
    row = choices[variant]
    target = weights(row)
    ref = initial["source"] if row is initial else row.get("patch", initial["source"])
    raw = patch_bytes(common, ref)
    before = patch_weights(raw)
    derived = row is not initial and "patch" not in row
    if derived:
        if before != weights(initial):
            raise ValueError("lineage base coefficients do not match registry")
        if target == before:
            raise ValueError("duplicate unchanged coefficient variation")
        replacement = ", ".join(map(str, target)).encode("ascii")
        raw = WEIGHT_LINE.sub(lambda m: m.group(1) + replacement + m.group(5), raw, count=1)
    elif before != target:
        raise ValueError("existing patch coefficients do not match registry")
    if patch_weights(raw) != target:
        raise ValueError("constructed patch coefficients do not match registry")
    # Restrict the native surface to the established ordering patch family.
    files = set(re.findall(rb"(?m)^diff --git a/([^ \r\n]+) b/([^ \r\n]+)\r?$", raw))
    expected = {(p.encode("ascii"), p.encode("ascii")) for p in EXPECTED_FILES}
    if files != expected:
        raise ValueError("unexpected native patch surface")
    return row, raw, ref, derived


def make_plan(common, cfg, config_file, name, variant, output):
    row, raw, ref, derived = resolve(common, cfg, variant)
    root = output / (name + "-" + variant)
    return dict(
        schema="lobe-octet-source-plan-v1",
        engine=cfg["name"], engine_id=cfg["id"], variant=variant,
        registry_status=row["status"],
        upstream_commit=common["upstream_stockfish_commit"],
        source_commit=common["source_commit"],
        registry_git_head=git(REPO, "rev-parse", "HEAD").decode().strip(),
        registry_git_status=git(REPO, "status", "--porcelain").decode("utf-8", errors="replace"),
        engine_config_sha256=digest(config_file.read_bytes()),
        common_config_sha256=digest((HERE / "common.json").read_bytes()),
        base_patch=ref, derived_coefficients_only=derived,
        generated_patch_sha256=digest(raw),
        weights=dict(zip(WEIGHT_KEYS, weights(row))),
        predicates=cfg["initial"]["predicates"],
        uci=common["uci"], baseline=common["baseline"],
        source_directory=str(root / "stockfish"),
        output_directory=str(root),
        build_status="not_built",
        limitations=[
            "Source materialization only, not a competitive engine certification.",
            "No compiler or network acquisition performed.",
            "All effective NNUE files and compiler settings must be pinned before a build or match.",
            "Separate native legality, timing, zero-change and parity gates are required.",
        ],
    ), raw


def prepare(plan, raw, upstream):
    pin = plan["upstream_commit"]
    if not re.fullmatch(r"[0-9a-f]{40}", pin):
        raise ValueError("upstream revision must be pinned")
    actual_root = Path(git(upstream, "rev-parse", "--show-toplevel").decode().strip()).resolve()
    if actual_root != upstream.resolve():
        raise ValueError("Stockfish must be a separate initialized local Git checkout")
    if git(upstream, "cat-file", "-t", pin).strip() != b"commit":
        raise ValueError("missing pinned upstream commit")
    root = Path(plan["output_directory"])
    work = Path(plan["source_directory"])
    if root.exists():
        raise FileExistsError("output already exists; choose a new --out directory: " + str(root))
    root.mkdir(parents=True, exist_ok=False)
    patch = root / "variant.patch"
    patch.write_bytes(raw)
    write_json(root / "plan.json", plan)
    try:
        # --detach never changes the current upstream worktree or branch.
        git(upstream, "worktree", "add", "--detach", work, pin, timeout=120)
        if git(work, "rev-parse", "HEAD").decode().strip() != pin:
            raise RuntimeError("unexpected worktree revision")
        if git(work, "status", "--porcelain"):
            raise RuntimeError("new worktree is not clean")
        git(work, "apply", "--check", "--index", patch)
        git(work, "apply", "--index", patch)
        changed = set(git(work, "diff", "--cached", "--name-only", "-z").decode().split("\0")) - {""}
        if changed != EXPECTED_FILES:
            raise RuntimeError("unexpected staged files: " + repr(changed))
        # Record the actual staged tree rather than trusting the patch name.
        staged_tree = git(work, "write-tree").decode().strip()
        diff = git(work, "diff", "--cached", "--binary")
        write_json(root / "prepared.json", dict(
            status="source_prepared_not_built", upstream_commit=pin,
            staged_tree=staged_tree, staged_diff_sha256=digest(diff),
            files=sorted(changed), patch_sha256=digest(raw),
        ))
    except BaseException as exc:
        write_json(root / "failure.json", dict(status="failed", error_type=type(exc).__name__,
                                               error=str(exc)))
        # Retain failure evidence; never delete or reset a worktree automatically.
        raise
    return root


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("engine", nargs="?", help="lowercase engine folder; omit for roster")
    p.add_argument("--variant", help="default: initial native variant")
    p.add_argument("--out", type=Path, default=DEFAULT_OUT)
    p.add_argument("--upstream", type=Path, default=UPSTREAM)
    p.add_argument("--prepare", action="store_true", help="explicitly create one source worktree")
    args = p.parse_args()
    common, engines = load_registry()
    if args.engine is None:
        if args.prepare or args.variant:
            p.error("select exactly one engine")
        for name, (cfg, _) in engines.items():
            native = [v["id"] for v in [cfg["initial"], *cfg["variations"]] if "weights" in v]
            deferred = [v["id"] for v in cfg["variations"] if "weights" not in v]
            print(name + ": " + ", ".join(native) +
                  (" | deferred: " + ", ".join(deferred) if deferred else ""))
        return 0
    if args.engine not in engines:
        p.error("unknown engine; omit engine to list roster")
    cfg, config = engines[args.engine]
    variant = safe_name(args.variant or cfg["initial"]["id"])
    output = args.out.resolve()
    upstream = args.upstream.resolve()
    # Never construct a worktree inside the LOBE or upstream source checkout.
    if output == REPO or REPO in output.parents or output == upstream or upstream in output.parents:
        p.error("--out must be outside both source checkouts")
    plan, raw = make_plan(common, cfg, config, args.engine, variant, output)
    print(json.dumps(plan, indent=2, sort_keys=True), flush=True)
    if not args.prepare:
        print("Preview only. No files written or engines launched.", flush=True)
        return 0
    root = prepare(plan, raw, upstream)
    print("Prepared source only: " + str(root), flush=True)
    print("Use existing local build and validation workflow after pinning all NNUE assets.", flush=True)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        print("OCTET construction refused: " + str(exc), file=sys.stderr)
        raise SystemExit(1)
