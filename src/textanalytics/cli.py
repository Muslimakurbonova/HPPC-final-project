from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from .core import scan_multiprocessing, scan_mpi, scan_serial
from .outputs import write_analysis_outputs


def main() -> None:
    parser = argparse.ArgumentParser(description="MapReduce text analytics for arXiv metadata JSONL")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="run a complete analysis and write CSV outputs")
    run.add_argument("--input", required=True, help="path to arxiv-metadata-oai-snapshot.json")
    run.add_argument("--out", default="outputs/run", help="output directory")
    run.add_argument("--method", choices=["serial", "multiprocessing", "mpi"], default="serial")
    run.add_argument("--workers", type=int, default=1, help="workers for multiprocessing; MPI uses mpiexec -n")
    run.add_argument("--tfidf-sample", type=int, default=4000, help="maximum abstract sample used for TF-IDF")

    args = parser.parse_args()
    if args.command == "run":
        if not Path(args.input).exists():
            raise SystemExit(f"Input file not found: {args.input}")
        started = time.perf_counter()
        if args.method == "serial":
            counts = scan_serial(args.input, sample_docs=args.tfidf_sample)
            workers = 1
        elif args.method == "multiprocessing":
            counts = scan_multiprocessing(args.input, workers=args.workers, sample_docs=args.tfidf_sample)
            workers = args.workers
        else:
            counts = scan_mpi(args.input, sample_docs=args.tfidf_sample)
            # Only rank zero has a result; it writes the outputs.
            try:
                from mpi4py import MPI
                rank = MPI.COMM_WORLD.Get_rank()
                workers = MPI.COMM_WORLD.Get_size()
            except ImportError:
                rank, workers = 0, 1
            if rank != 0:
                return
        elapsed = time.perf_counter() - started
        write_analysis_outputs(counts, args.out, args.method, workers, elapsed, args.tfidf_sample)
        print(json.dumps({"status": "complete", "method": args.method, "workers": workers,
                          "valid_records": counts.records_valid, "elapsed_seconds": round(elapsed, 3),
                          "output_directory": str(args.out)}, indent=2))


if __name__ == "__main__":
    main()
