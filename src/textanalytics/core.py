"""Core MapReduce text analytics for the arXiv metadata snapshot.

Input format: newline-delimited JSON (one metadata record per line).
The counters are deliberately simple and picklable so the same map function can
run serially, in Python multiprocessing workers, or in MPI ranks.
"""
from __future__ import annotations

import json
import math
import random
import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Iterable

TOKEN_RE = re.compile(r"[a-z][a-z0-9-]{1,}")
STOP_WORDS = {
    "a", "about", "above", "after", "again", "against", "all", "also", "am", "an", "and",
    "any", "are", "as", "at", "be", "because", "been", "before", "being", "below",
    "between", "both", "but", "by", "can", "could", "did", "do", "does", "doing",
    "down", "during", "each", "few", "for", "from", "further", "had", "has", "have",
    "having", "he", "her", "here", "hers", "herself", "him", "himself", "his", "how",
    "i", "if", "in", "into", "is", "it", "its", "itself", "just", "me", "more", "most",
    "my", "myself", "no", "nor", "not", "now", "of", "off", "on", "once", "only", "or",
    "other", "our", "ours", "ourselves", "out", "over", "own", "same", "she", "should",
    "so", "some", "such", "than", "that", "the", "their", "theirs", "them", "themselves",
    "then", "there", "these", "they", "this", "those", "through", "to", "too", "under",
    "until", "up", "very", "was", "we", "were", "what", "when", "where", "which", "while",
    "who", "whom", "why", "with", "would", "you", "your", "yours", "yourself", "yourselves",
    "using", "use", "used", "based", "paper", "approach", "method", "methods", "result", "results",
    "show", "shows", "shown", "also", "one", "two", "new", "work", "study",
}


@dataclass
class PartialCounts:
    """Local aggregate counters produced by one serial worker/rank."""
    word_field: Counter = field(default_factory=Counter)
    phrase_field: Counter = field(default_factory=Counter)
    word_year: Counter = field(default_factory=Counter)
    phrase_year: Counter = field(default_factory=Counter)
    year_docs: Counter = field(default_factory=Counter)
    year_tokens: Counter = field(default_factory=Counter)
    field_docs: Counter = field(default_factory=Counter)
    records_read: int = 0
    records_valid: int = 0
    tfidf_sample: list = field(default_factory=list)


def tokenize(text: str) -> list[str]:
    """Lowercase and tokenize an abstract; remove common English stop words."""
    return [t for t in TOKEN_RE.findall((text or "").lower()) if t not in STOP_WORDS]


def get_primary_category(record: dict) -> str:
    raw = str(record.get("categories") or "unknown").strip()
    return raw.split()[0] if raw else "unknown"


def get_year(record: dict) -> int | None:
    """Use the first version's creation date; fall back to update_date."""
    versions = record.get("versions") or []
    if versions and isinstance(versions, list):
        created = (versions[0] or {}).get("created")
        if created:
            try:
                return parsedate_to_datetime(created).year
            except (TypeError, ValueError, OverflowError):
                pass
    update_date = str(record.get("update_date") or "")
    if len(update_date) >= 4 and update_date[:4].isdigit():
        year = int(update_date[:4])
        if 1900 <= year <= 2100:
            return year
    return None


def _sample_add(sample: list, candidate: tuple[str, str], seen: int, capacity: int, rng: random.Random) -> None:
    if capacity <= 0:
        return
    if len(sample) < capacity:
        sample.append(candidate)
    else:
        idx = rng.randrange(seen)
        if idx < capacity:
            sample[idx] = candidate


def process_file_range(
    file_path: str,
    start: int,
    end: int,
    sample_capacity: int = 0,
    seed: int = 17,
) -> PartialCounts:
    """Map a byte range of a JSONL file into local word/phrase counters.

    Byte ranges are aligned to line starts. A line whose first byte is before
    ``end`` belongs to this worker, even if its final byte crosses ``end``.
    The next worker discards that partial line, so no record is counted twice.
    """
    path = Path(file_path)
    result = PartialCounts()
    rng = random.Random(seed)
    sampled_seen = 0
    file_size = path.stat().st_size
    start = max(0, min(start, file_size))
    end = max(start, min(end, file_size))

    with path.open("rb") as handle:
        if start > 0:
            handle.seek(start - 1)
            previous = handle.read(1)
            if previous != b"\n":
                handle.readline()
        else:
            handle.seek(0)

        while True:
            line_start = handle.tell()
            if line_start >= end:
                break
            raw = handle.readline()
            if not raw:
                break
            result.records_read += 1
            try:
                record = json.loads(raw)
            except (json.JSONDecodeError, UnicodeDecodeError):
                continue
            if not isinstance(record, dict):
                continue
            abstract = str(record.get("abstract") or "").replace("\n", " ").strip()
            if not abstract:
                continue
            category = get_primary_category(record)
            year = get_year(record)
            tokens = tokenize(abstract)
            if not tokens:
                continue

            result.records_valid += 1
            result.field_docs[category] += 1
            if year is not None:
                result.year_docs[year] += 1
                result.year_tokens[year] += len(tokens)
                result.word_year.update((year, token) for token in tokens)
                if len(tokens) > 1:
                    result.phrase_year.update((year, f"{tokens[i]} {tokens[i + 1]}") for i in range(len(tokens) - 1))
            result.word_field.update((category, token) for token in tokens)
            if len(tokens) > 1:
                result.phrase_field.update((category, f"{tokens[i]} {tokens[i + 1]}") for i in range(len(tokens) - 1))

            sampled_seen += 1
            _sample_add(result.tfidf_sample, (category, abstract), sampled_seen, sample_capacity, rng)
    return result


def merge_partials(partials: Iterable[PartialCounts], sample_capacity: int = 0, seed: int = 2026) -> PartialCounts:
    merged = PartialCounts()
    all_samples: list[tuple[str, str]] = []
    for part in partials:
        merged.word_field.update(part.word_field)
        merged.phrase_field.update(part.phrase_field)
        merged.word_year.update(part.word_year)
        merged.phrase_year.update(part.phrase_year)
        merged.year_docs.update(part.year_docs)
        merged.year_tokens.update(part.year_tokens)
        merged.field_docs.update(part.field_docs)
        merged.records_read += part.records_read
        merged.records_valid += part.records_valid
        all_samples.extend(part.tfidf_sample)
    if sample_capacity > 0 and len(all_samples) > sample_capacity:
        rng = random.Random(seed)
        all_samples = rng.sample(all_samples, sample_capacity)
    merged.tfidf_sample = all_samples
    return merged


def byte_partitions(file_path: str, workers: int) -> list[tuple[int, int]]:
    if workers < 1:
        raise ValueError("workers must be >= 1")
    size = Path(file_path).stat().st_size
    return [(size * i // workers, size * (i + 1) // workers) for i in range(workers)]


def scan_serial(file_path: str, sample_docs: int = 0) -> PartialCounts:
    size = Path(file_path).stat().st_size
    return process_file_range(file_path, 0, size, sample_docs, seed=17)


def _scan_worker(args: tuple) -> PartialCounts:
    return process_file_range(*args)


def scan_multiprocessing(file_path: str, workers: int, sample_docs: int = 0) -> PartialCounts:
    from multiprocessing import get_context

    partitions = byte_partitions(file_path, workers)
    per_worker_sample = int(math.ceil(sample_docs / workers)) if sample_docs else 0
    tasks = [
        (file_path, start, end, per_worker_sample, 17 + i)
        for i, (start, end) in enumerate(partitions)
    ]
    context = get_context("spawn")
    with context.Pool(processes=workers) as pool:
        partials = pool.map(_scan_worker, tasks)
    return merge_partials(partials, sample_capacity=sample_docs)


def scan_mpi(file_path: str, sample_docs: int = 0):
    """MPI map + gather/reduce. Returns merged counts on rank zero only."""
    try:
        from mpi4py import MPI
    except ImportError as exc:
        raise RuntimeError("MPI method requested but mpi4py is not installed") from exc

    comm = MPI.COMM_WORLD
    rank = comm.Get_rank()
    size = comm.Get_size()
    start, end = byte_partitions(file_path, size)[rank]
    per_rank_sample = int(math.ceil(sample_docs / size)) if sample_docs else 0
    local = process_file_range(file_path, start, end, per_rank_sample, seed=17 + rank)
    gathered = comm.gather(local, root=0)
    if rank == 0:
        return merge_partials(gathered, sample_capacity=sample_docs)
    return None
