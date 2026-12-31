#!/usr/bin/env python3
"""Compare the correctness-critical CSV outputs from two analysis runs."""
import argparse
import csv
from pathlib import Path

FILES = ["word_counts_by_field.csv", "phrase_counts_by_field.csv", "word_counts_by_year.csv", "phrase_counts_by_year.csv", "year_totals.csv", "field_totals.csv"]

def read(path: Path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.reader(f))

def main():
    p = argparse.ArgumentParser()
    p.add_argument("reference")
    p.add_argument("parallel")
    args = p.parse_args()
    a, b = Path(args.reference), Path(args.parallel)
    errors = []
    for name in FILES:
        left, right = read(a / name), read(b / name)
        if left != right:
            errors.append(name)
    if errors:
        print("FAIL: outputs differ: " + ", ".join(errors))
        raise SystemExit(1)
    print("PASS: serial and parallel word/phrase/year counters are identical.")

if __name__ == "__main__":
    main()
