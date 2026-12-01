"""Locate existing frozen assets without substituting a different model or binary."""
import hashlib
from pathlib import Path
import sys


def digest(path):
    with path.open("rb") as f:
        hasher = hashlib.sha256()
        for block in iter(lambda: f.read(1024 * 1024), b""):
            hasher.update(block)
        return hasher.hexdigest()


def resolve_exact(explicit, candidates, expected, label, *, prompt=None):
    checked=[]
    def inspect(path):
        path=Path(path).expanduser().resolve()
        if path in checked:
            return None
        checked.append(path)
        if not path.is_file():
            return None
        actual=digest(path)
        if actual==expected:
            return path
        print(f"Skipping {label}: SHA-256 mismatch at {path}",flush=True)
        return None
    if explicit is not None:
        hit=inspect(explicit)
        if hit is None:
            raise ValueError(f"Explicit {label} missing or SHA-256 mismatch: {explicit}; expected {expected}")
        return hit
    for candidate in candidates:
        hit=inspect(candidate)
        if hit is not None:
            return hit
    print(f"Could not locate exact {label}. Expected SHA-256: {expected}",flush=True)
    for p in checked:
        print("  Checked:",p,flush=True)
    if prompt is None and sys.stdin.isatty():
        prompt=input
    if prompt is not None:
        value=prompt(f"Enter existing {label} path (blank to stop): ").strip().strip('"')
        if value:
            hit=inspect(value)
            if hit is not None:
                return hit
    raise FileNotFoundError(f"No matching {label}; provide its exact existing path. No download or rebuild was attempted.")
