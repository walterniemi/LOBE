"""Use F002 runner with --reference-nodes to evaluate a selected move at a larger budget."""
from pathlib import Path
import runpy
if __name__ == "__main__":
    runpy.run_path(str(Path(__file__).resolve().parents[1] / "benchmarks" / "benchmark_runner.py"), run_name="__main__")
