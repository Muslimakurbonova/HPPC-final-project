#!/usr/bin/env python3
"""Create report-ready plots from the generated analysis and scaling CSV files."""
from __future__ import annotations
import argparse
import csv
from collections import Counter
from pathlib import Path
import matplotlib.pyplot as plt


def read_rows(path: Path):
    if not path.exists():
        raise FileNotFoundError(path)
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def save_top_words(analysis_dir: Path, out: Path, top_n: int):
    rows = read_rows(analysis_dir / "word_counts_by_field.csv")
    totals = Counter()
    for row in rows:
        totals[row["word"]] += int(row["count"])
    data = totals.most_common(top_n)
    if not data:
        return
    labels, values = zip(*data)
    fig, ax = plt.subplots(figsize=(10, 5.5))
    ax.barh(list(labels)[::-1], list(values)[::-1])
    ax.set_title(f"Top {len(data)} words across primary categories")
    ax.set_xlabel("Count")
    fig.tight_layout()
    fig.savefig(out / "top_words.png", dpi=180)
    plt.close(fig)


def save_top_categories(analysis_dir: Path, out: Path, top_n: int):
    rows = read_rows(analysis_dir / "field_totals.csv")
    rows.sort(key=lambda r: int(r["documents"]), reverse=True)
    rows = rows[:top_n]
    if not rows:
        return
    labels = [r["field"] for r in rows]
    values = [int(r["documents"]) for r in rows]
    fig, ax = plt.subplots(figsize=(10, 5.5))
    ax.barh(labels[::-1], values[::-1])
    ax.set_title(f"Top {len(rows)} arXiv primary categories by usable abstracts")
    ax.set_xlabel("Number of abstracts")
    fig.tight_layout()
    fig.savefig(out / "top_categories.png", dpi=180)
    plt.close(fig)


def save_growth(analysis_dir: Path, out: Path, top_n: int):
    rows = read_rows(analysis_dir / "fastest_growing_terms.csv")
    rows.sort(key=lambda r: float(r["increase_per_million"]), reverse=True)
    rows = rows[:top_n]
    if not rows:
        return
    labels = [r["word"] for r in rows]
    values = [float(r["increase_per_million"]) for r in rows]
    fig, ax = plt.subplots(figsize=(10, 5.5))
    ax.barh(labels[::-1], values[::-1])
    ax.set_title("Terms with the largest increase in normalized frequency")
    ax.set_xlabel("Increase in occurrences per million filtered tokens")
    fig.tight_layout()
    fig.savefig(out / "fastest_growing_terms.png", dpi=180)
    plt.close(fig)


def save_scaling(scaling_dir: Path, out: Path, experiment: str):
    filename = "strong_scaling.csv" if experiment == "strong" else "weak_scaling.csv"
    rows = read_rows(scaling_dir / filename)
    by_series = {}
    for row in rows:
        key = (row["platform"], row["method"])
        by_series.setdefault(key, {}).setdefault(int(row["workers"]), []).append(float(row["seconds"]))
    if not by_series:
        return
    fig, ax = plt.subplots(figsize=(9, 5.5))
    for (platform, method), values in sorted(by_series.items()):
        xs = sorted(values)
        ys = [sorted(values[x])[len(values[x]) // 2] for x in xs]
        ax.plot(xs, ys, marker="o", label=f"{platform} - {method}")
    ax.set_xlabel("Workers / MPI ranks")
    ax.set_ylabel("Median runtime (seconds)")
    ax.set_title("Strong scaling: fixed records" if experiment == "strong" else "Weak scaling: records grow with workers")
    ax.legend(fontsize=8)
    ax.grid(True, alpha=0.25)
    fig.tight_layout()
    fig.savefig(out / f"{experiment}_scaling_runtime.png", dpi=180)
    plt.close(fig)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--analysis", required=True, help="Directory from textanalytics.cli run")
    p.add_argument("--scaling", help="Directory containing strong_scaling.csv and weak_scaling.csv")
    p.add_argument("--out", default="outputs/figures")
    p.add_argument("--top-n", type=int, default=15)
    args = p.parse_args()
    analysis_dir = Path(args.analysis)
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    save_top_words(analysis_dir, out, args.top_n)
    save_top_categories(analysis_dir, out, args.top_n)
    save_growth(analysis_dir, out, args.top_n)
    if args.scaling:
        save_scaling(Path(args.scaling), out, "strong")
        save_scaling(Path(args.scaling), out, "weak")
    print(f"Charts written to: {out.resolve()}")

if __name__ == "__main__":
    main()
