from __future__ import annotations

import argparse
import csv
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from statistics import median


def make_prefix_subset(source: Path, destination: Path, max_records: int) -> int:
    """Create a deterministic first-N JSONL subset; preprocessing is outside timing."""
    count = 0
    with source.open("rb") as src, destination.open("wb") as dst:
        for line in src:
            if not line.strip():
                continue
            dst.write(line if line.endswith(b"\n") else line + b"\n")
            count += 1
            if count >= max_records:
                break
    return count


def run_worker(method: str, input_path: Path, workers: int, repeats: int, out_json: Path, project_root: Path) -> list[float]:
    command = [sys.executable, "-m", "textanalytics.bench_worker", "--method", method,
               "--input", str(input_path), "--workers", str(workers), "--repeats", str(repeats),
               "--out-json", str(out_json)]
    env = os.environ.copy()
    src = str(project_root / "src")
    env["PYTHONPATH"] = src + os.pathsep + env.get("PYTHONPATH", "")
    if method == "mpi":
        mpiexec = shutil.which("mpiexec") or shutil.which("mpirun")
        if not mpiexec:
            raise RuntimeError("mpiexec/mpirun not found. Install an MPI runtime, then install mpi4py.")
        command = [mpiexec, "-n", str(workers)] + command
        # Required for running Open MPI in a root-owned Docker/Colab container.
        env.setdefault("OMPI_ALLOW_RUN_AS_ROOT", "1")
        env.setdefault("OMPI_ALLOW_RUN_AS_ROOT_CONFIRM", "1")
    completed = subprocess.run(command, env=env, cwd=project_root, text=True, capture_output=True)
    if completed.returncode != 0:
        raise RuntimeError(f"Benchmark command failed ({method}, workers={workers}):\n{completed.stdout}\n{completed.stderr}")
    if not out_json.exists():
        raise RuntimeError(f"Benchmark worker did not create result file: {out_json}\n{completed.stdout}\n{completed.stderr}")
    return json.loads(out_json.read_text(encoding="utf-8"))["times"]


def write_rows(path: Path, rows: list[dict], fields: list[str]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Strong/weak scaling benchmark for text analytics MapReduce")
    parser.add_argument("--input", required=True, help="Path to the arXiv JSONL metadata snapshot")
    parser.add_argument("--out", default="outputs/benchmarks")
    parser.add_argument("--platform", required=True, help="Use the same labels on both machines, e.g. laptop or colab")
    parser.add_argument("--workers", default="1,2,4", help="Comma-separated worker/rank counts")
    parser.add_argument("--strong-records", type=int, default=50000)
    parser.add_argument("--weak-records-per-worker", type=int, default=20000)
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()

    source = Path(args.input).resolve()
    if not source.exists():
        raise SystemExit(f"Input file not found: {source}")
    worker_counts = sorted({int(v.strip()) for v in args.workers.split(",") if v.strip()})
    if not worker_counts or min(worker_counts) < 1:
        raise SystemExit("--workers must contain positive integers")
    if args.repeats < 1 or args.strong_records < 1 or args.weak_records_per_worker < 1:
        raise SystemExit("record counts and repeats must be positive")

    project_root = Path(__file__).resolve().parents[2]
    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    strong_rows: list[dict] = []
    weak_rows: list[dict] = []

    with tempfile.TemporaryDirectory(prefix="arxiv-bench-") as temp:
        temp_dir = Path(temp)
        # Strong scaling: fixed input size, increasing worker count.
        strong_input = temp_dir / "strong.jsonl"
        actual_strong = make_prefix_subset(source, strong_input, args.strong_records)
        baseline_json = temp_dir / "strong-serial.json"
        baseline_times = run_worker("serial", strong_input, 1, args.repeats, baseline_json, project_root)
        serial_median = median(baseline_times)
        for rep, seconds in enumerate(baseline_times, start=1):
            strong_rows.append({"platform": args.platform, "experiment": "strong", "method": "serial",
                                "workers": 1, "records": actual_strong, "repeat": rep,
                                "seconds": round(seconds, 6), "speedup_vs_serial": 1.0, "efficiency": 1.0})
        for method in ("multiprocessing", "mpi"):
            for workers in worker_counts:
                out_json = temp_dir / f"strong-{method}-{workers}.json"
                times = run_worker(method, strong_input, workers, args.repeats, out_json, project_root)
                for rep, seconds in enumerate(times, start=1):
                    speedup = serial_median / seconds if seconds else 0.0
                    strong_rows.append({"platform": args.platform, "experiment": "strong", "method": method,
                                        "workers": workers, "records": actual_strong, "repeat": rep,
                                        "seconds": round(seconds, 6), "speedup_vs_serial": round(speedup, 4),
                                        "efficiency": round(speedup / workers, 4)})

        # Weak scaling: keep records per worker approximately constant.
        weak_baseline_seconds = None
        for workers in worker_counts:
            requested = args.weak_records_per_worker * workers
            weak_input = temp_dir / f"weak-{workers}.jsonl"
            actual = make_prefix_subset(source, weak_input, requested)
            for method in ("multiprocessing", "mpi"):
                out_json = temp_dir / f"weak-{method}-{workers}.json"
                times = run_worker(method, weak_input, workers, args.repeats, out_json, project_root)
                if workers == worker_counts[0] and method == "multiprocessing":
                    weak_baseline_seconds = median(times)
                reference = weak_baseline_seconds or median(times)
                for rep, seconds in enumerate(times, start=1):
                    weak_rows.append({"platform": args.platform, "experiment": "weak", "method": method,
                                      "workers": workers, "records": actual, "records_per_worker": round(actual / workers, 2),
                                      "repeat": rep, "seconds": round(seconds, 6),
                                      "weak_efficiency_vs_first_mp_run": round(reference / seconds, 4) if seconds else 0.0})

    # Also write compact median summaries so the report can quote measured values directly.
    strong_groups = {}
    for row in strong_rows:
        strong_groups.setdefault((row["method"], row["workers"]), []).append(row)
    serial_median = median(float(r["seconds"]) for r in strong_groups[("serial", 1)])
    strong_summary = []
    for (method, workers), group in sorted(strong_groups.items()):
        median_seconds = median(float(r["seconds"]) for r in group)
        speedup = serial_median / median_seconds if median_seconds else 0.0
        strong_summary.append({"platform": args.platform, "method": method, "workers": workers,
                               "records": actual_strong, "median_seconds": round(median_seconds, 6),
                               "speedup_vs_serial": round(speedup, 4),
                               "efficiency": round(speedup / workers, 4)})

    weak_groups = {}
    for row in weak_rows:
        weak_groups.setdefault((row["method"], row["workers"]), []).append(row)
    baseline_key = ("multiprocessing", worker_counts[0])
    weak_reference = median(float(r["seconds"]) for r in weak_groups[baseline_key])
    weak_summary = []
    for (method, workers), group in sorted(weak_groups.items()):
        median_seconds = median(float(r["seconds"]) for r in group)
        first_row = group[0]
        weak_summary.append({"platform": args.platform, "method": method, "workers": workers,
                             "records": first_row["records"], "records_per_worker": first_row["records_per_worker"],
                             "median_seconds": round(median_seconds, 6),
                             "weak_efficiency_vs_first_mp_run": round(weak_reference / median_seconds, 4) if median_seconds else 0.0})

    write_rows(out_dir / "strong_scaling.csv", strong_rows,
               ["platform", "experiment", "method", "workers", "records", "repeat", "seconds", "speedup_vs_serial", "efficiency"])
    write_rows(out_dir / "weak_scaling.csv", weak_rows,
               ["platform", "experiment", "method", "workers", "records", "records_per_worker", "repeat", "seconds", "weak_efficiency_vs_first_mp_run"])
    write_rows(out_dir / "strong_scaling_summary.csv", strong_summary,
               ["platform", "method", "workers", "records", "median_seconds", "speedup_vs_serial", "efficiency"])
    write_rows(out_dir / "weak_scaling_summary.csv", weak_summary,
               ["platform", "method", "workers", "records", "records_per_worker", "median_seconds", "weak_efficiency_vs_first_mp_run"])
    print(json.dumps({"status": "complete", "platform": args.platform,
                      "strong_records": actual_strong, "worker_counts": worker_counts,
                      "repeats": args.repeats, "strong_csv": str(out_dir / "strong_scaling.csv"),
                      "weak_csv": str(out_dir / "weak_scaling.csv"),
                      "strong_summary_csv": str(out_dir / "strong_scaling_summary.csv"),
                      "weak_summary_csv": str(out_dir / "weak_scaling_summary.csv")}, indent=2))


if __name__ == "__main__":
    main()
