"""Inventory the local training host or round-trip one unchanged N0 through its trainer."""
import argparse
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile

from networks import PROFILES, engine_batch, file_hash, header, require_net


def command(*args):
    return subprocess.check_output(args, text=True, timeout=30).strip()


def memory():
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes
        class MemoryStatus(ctypes.Structure):
            _fields_ = [("length", wintypes.DWORD), ("load", wintypes.DWORD)] + [
                (name, ctypes.c_ulonglong) for name in
                ("total", "available", "page", "free_page", "virtual", "free_virtual", "extended")]
        info = MemoryStatus()
        info.length = ctypes.sizeof(info)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(info)):
            return info.total
    elif hasattr(os, "sysconf") and "SC_PHYS_PAGES" in os.sysconf_names:
        return os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")
    return None


def accelerators():
    if shutil.which("nvidia-smi"):
        try:
            return {"nvidia_name_and_vram_mib": command("nvidia-smi",
                    "--query-gpu=name,memory.total", "--format=csv,noheader,nounits").splitlines()}
        except (subprocess.SubprocessError, OSError) as exc:
            return {"status": str(exc)}
    try:
        import torch
        return {"torch": torch.__version__, "devices": [
            {"name": torch.cuda.get_device_name(i), "vram_bytes": torch.cuda.get_device_properties(i).total_memory}
            for i in range(torch.cuda.device_count())], "mps": torch.backends.mps.is_available()}
    except (ImportError, OSError) as exc:
        return {"status": f"GPU inventory unavailable: {exc}"}


def inventory(a):
    nets = {}
    for name, profile in PROFILES.items():
        path = getattr(a, name)
        if path is not None:
            require_net(path, profile)
            nets[name] = dict(**profile, **header(path), bytes=path.stat().st_size,
                              layer_widths=[1024, 32, 32], layer_stacks=8, psqt_buckets=8)
    bins = set()
    for path in a.data:
        path = path.resolve(strict=True)
        if path.is_dir():
            bins.update(p.resolve() for p in path.rglob("*.binpack") if p.is_file())
        elif path.suffix.lower() == ".binpack":
            bins.add(path)
        else:
            raise ValueError(f"Expected a binpack or directory: {path}")
    return dict(host=platform.platform(), ram_bytes=memory(), gpu=accelerators(),
                disk_path=str(a.storage.resolve()), disk_free_bytes=shutil.disk_usage(a.storage).free,
                scanned=[str(p) for p in a.data], binpacks={str(p): p.stat().st_size for p in sorted(bins)},
                networks=nets)


def roundtrip(a):
    profile = PROFILES[a.profile]
    source = a.net.resolve(strict=True)
    require_net(source, profile)
    trainer = a.trainer.resolve(strict=True)
    if command("git", "-C", str(trainer), "rev-parse", "HEAD") != profile["revision"]:
        raise ValueError(f"Expected {profile['trainer']} at {profile['revision']}")
    if command("git", "-C", str(trainer), "status", "--porcelain", "--untracked-files=no"):
        raise ValueError("Trainer has tracked changes")
    with tempfile.TemporaryDirectory(dir=a.scratch) as td:
        tmp = Path(td).resolve()
        model, exported = tmp / "weights.pt", tmp / "reexport.nnue"
        for src, dst in [(source, model), (model, exported)]:
            subprocess.run([sys.executable, str(trainer / "serialize.py"), str(src), str(dst)],
                           cwd=trainer, stdout=sys.stderr, check=True)
        canonical = []
        for i, net in enumerate((source, exported)):
            name = f"canonical-{i}.nnue"
            engine_batch(a.engine, net, ["position startpos", "eval", "export_net " + name], tmp)
            canonical.append(header(tmp / name))
        keys = ("version", "architecture_hash", "parameter_payload_sha256")
        unchanged = all(canonical[0][k] == canonical[1][k] for k in keys)
        return dict(unchanged_parameters=unchanged, profile=a.profile, trainer=profile["revision"],
                    engine_sha256=file_hash(a.engine), original_sha256=profile["sha256"],
                    exported_sha256=file_hash(exported), canonical=canonical)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    inv = sub.add_parser("inventory")
    for name in PROFILES:
        inv.add_argument("--" + name, type=Path)
    inv.add_argument("--data", type=Path, action="append", default=[])
    inv.add_argument("--storage", type=Path, default=Path.cwd())
    rt = sub.add_parser("roundtrip")
    rt.add_argument("--profile", required=True, choices=PROFILES)
    for key in ("trainer", "engine", "net"):
        rt.add_argument("--" + key, required=True, type=Path)
    rt.add_argument("--scratch", type=Path)
    a = p.parse_args()
    report = inventory(a) if a.action == "inventory" else roundtrip(a)
    print(json.dumps(report, indent=2))
    return 0 if report.get("unchanged_parameters", True) else 1


if __name__ == "__main__":
    sys.exit(main())
