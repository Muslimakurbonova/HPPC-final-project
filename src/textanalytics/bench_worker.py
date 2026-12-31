"""Internal benchmark worker launched by benchmark.py (including under mpiexec)."""
from __future__ import annotations
import argparse
import json
import time
from pathlib import Path

from .core import scan_multiprocessing, scan_mpi, scan_serial


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--method", choices=["serial", "multiprocessing", "mpi"], required=True)
    p.add_argument("--input", required=True)
    p.add_argument("--workers", type=int, default=1)
    p.add_argument("--repeats", type=int, default=3)
    p.add_argument("--out-json", required=True)
    args = p.parse_args()

    times = []
    if args.method == "mpi":
        from mpi4py import MPI
        comm = MPI.COMM_WORLD
        rank = comm.Get_rank()
        for _ in range(args.repeats):
            comm.Barrier()
            start = time.perf_counter()
            scan_mpi(args.input, sample_docs=0)
            comm.Barrier()
            if rank == 0:
                times.append(time.perf_counter() - start)
        if rank == 0:
            Path(args.out_json).write_text(json.dumps({"times": times}), encoding="utf-8")
    else:
        for _ in range(args.repeats):
            start = time.perf_counter()
            if args.method == "serial":
                scan_serial(args.input, sample_docs=0)
            else:
                scan_multiprocessing(args.input, workers=args.workers, sample_docs=0)
            times.append(time.perf_counter() - start)
        Path(args.out_json).write_text(json.dumps({"times": times}), encoding="utf-8")


if __name__ == "__main__":
    main()
