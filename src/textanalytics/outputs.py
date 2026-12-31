from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path
from typing import Iterable

from .core import PartialCounts


def _write_csv(path: Path, headers: list[str], rows: Iterable[tuple]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(headers)
        writer.writerows(rows)


def write_analysis_outputs(counts: PartialCounts, out_dir: str, method: str, workers: int, elapsed_seconds: float, tfidf_sample_docs: int) -> None:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    _write_csv(out / "word_counts_by_field.csv", ["field", "word", "count"],
               ((field, word, count) for (field, word), count in sorted(counts.word_field.items())))
    _write_csv(out / "phrase_counts_by_field.csv", ["field", "phrase", "count"],
               ((field, phrase, count) for (field, phrase), count in sorted(counts.phrase_field.items())))
    _write_csv(out / "word_counts_by_year.csv", ["year", "word", "count"],
               ((year, word, count) for (year, word), count in sorted(counts.word_year.items())))
    _write_csv(out / "phrase_counts_by_year.csv", ["year", "phrase", "count"],
               ((year, phrase, count) for (year, phrase), count in sorted(counts.phrase_year.items())))
    _write_csv(out / "year_totals.csv", ["year", "documents", "filtered_tokens"],
               ((year, counts.year_docs[year], counts.year_tokens[year]) for year in sorted(counts.year_docs)))
    _write_csv(out / "field_totals.csv", ["field", "documents"],
               ((field, count) for field, count in sorted(counts.field_docs.items())))

    # Compare the latest three available years with the previous three available years.
    years = sorted(counts.year_tokens)
    growth_rows = []
    if len(years) >= 6:
        prior_years, recent_years = years[-6:-3], years[-3:]
        prior_total = sum(counts.year_tokens[y] for y in prior_years)
        recent_total = sum(counts.year_tokens[y] for y in recent_years)
        prior_counts = Counter()
        recent_counts = Counter()
        for (year, word), count in counts.word_year.items():
            if year in prior_years:
                prior_counts[word] += count
            elif year in recent_years:
                recent_counts[word] += count
        for word in set(prior_counts) | set(recent_counts):
            prior_rate = (prior_counts[word] / prior_total * 1_000_000) if prior_total else 0.0
            recent_rate = (recent_counts[word] / recent_total * 1_000_000) if recent_total else 0.0
            # A modest support floor avoids presenting one-off rare terms as trends.
            if prior_counts[word] + recent_counts[word] < 8:
                continue
            growth_rows.append((word, ",".join(map(str, prior_years)), ",".join(map(str, recent_years)),
                                round(prior_rate, 4), round(recent_rate, 4), round(recent_rate - prior_rate, 4),
                                round((recent_rate + 1.0) / (prior_rate + 1.0), 4)))
        growth_rows.sort(key=lambda row: row[5], reverse=True)
    _write_csv(out / "fastest_growing_terms.csv",
               ["word", "baseline_years", "recent_years", "baseline_per_million", "recent_per_million", "increase_per_million", "smoothed_rate_ratio"],
               growth_rows[:500])

    tfidf_rows = compute_tfidf(counts.tfidf_sample)
    _write_csv(out / "tfidf_by_field.csv", ["field", "term", "mean_tfidf"], tfidf_rows)

    metadata = {
        "method": method,
        "workers": int(workers),
        "elapsed_seconds": round(float(elapsed_seconds), 6),
        "records_read": counts.records_read,
        "records_with_usable_abstract": counts.records_valid,
        "fields": len(counts.field_docs),
        "years": sorted(counts.year_docs),
        "tfidf_sample_documents": len(counts.tfidf_sample),
        "tfidf_requested_sample_documents": int(tfidf_sample_docs),
        "tokenization": "lowercase alphabetic/alphanumeric tokens; custom English stop-word removal",
        "year_definition": "first version creation year; update_date fallback",
        "growth_definition": "normalized token frequency per million; latest 3 available years vs previous 3; support floor 8 counts",
    }
    (out / "run_metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")


def compute_tfidf(sample: list[tuple[str, str]], top_k: int = 20) -> list[tuple]:
    if not sample:
        return []
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
    except ImportError:
        return []
    categories = [row[0] for row in sample]
    abstracts = [row[1] for row in sample]
    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), min_df=2, max_features=12000,
                                 token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z0-9-]{1,}\b", sublinear_tf=True)
    try:
        matrix = vectorizer.fit_transform(abstracts)
    except ValueError:
        return []
    terms = vectorizer.get_feature_names_out()
    category_rows = []
    import numpy as np
    for category in sorted(set(categories)):
        indices = [i for i, value in enumerate(categories) if value == category]
        if len(indices) < 2:
            continue
        mean_values = np.asarray(matrix[indices].mean(axis=0)).ravel()
        top_indices = mean_values.argsort()[::-1][:top_k]
        category_rows.extend((category, str(terms[i]), round(float(mean_values[i]), 8)) for i in top_indices if mean_values[i] > 0)
    category_rows.sort(key=lambda row: (row[0], -row[2], row[1]))
    return category_rows
