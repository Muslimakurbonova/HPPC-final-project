# Empirical results and evidence notes

## MacBook Air direct CLI run (from user's terminal screenshot)

- Input: first 20,000 JSONL records from the arXiv metadata snapshot.
- Serial: 1.804 s (one observed run).
- Multiprocessing, 2 workers: 2.198 s (one observed run).
- MPI, 2 ranks: 3.555 s (one observed run).
- Serial vs multiprocessing: PASS; serial vs MPI: PASS.
- Four unit tests passed.

These are direct CLI run times, not repeated scaling medians.

## Colab strong scaling (three repetitions)

| platform   | method          |   workers |   records |   median_seconds |   speedup_vs_serial |   efficiency |
|:-----------|:----------------|----------:|----------:|-----------------:|--------------------:|-------------:|
| colab      | mpi             |         1 |     10000 |          4.26044 |              0.7511 |       0.7511 |
| colab      | mpi             |         2 |     10000 |          4.69382 |              0.6817 |       0.3409 |
| colab      | multiprocessing |         1 |     10000 |          4.49581 |              0.7118 |       0.7118 |
| colab      | multiprocessing |         2 |     10000 |          4.33438 |              0.7383 |       0.3691 |
| colab      | serial          |         1 |     10000 |          3.19991 |              1      |       1      |

Input size: 10,000 records.

## Colab weak scaling (three repetitions)

| platform   | method          |   workers |   records |   records_per_worker |   median_seconds |   weak_efficiency_vs_first_mp_run |
|:-----------|:----------------|----------:|----------:|---------------------:|-----------------:|----------------------------------:|
| colab      | mpi             |         1 |      5000 |                 5000 |          2.82434 |                            0.8415 |
| colab      | mpi             |         2 |     10000 |                 5000 |          4.88782 |                            0.4862 |
| colab      | multiprocessing |         1 |      5000 |                 5000 |          2.37664 |                            1      |
| colab      | multiprocessing |         2 |     10000 |                 5000 |          4.28792 |                            0.5543 |

Input sizes: 5,000 records at one worker and 10,000 records at two workers (5,000 per worker). Weak efficiency is the metric defined by the benchmark CSV: reference to the first one-worker multiprocessing median.

## Evidence boundary

The uploaded ZIP contained the four Colab scaling CSVs only. It did not include Mac scaling CSV contents or the Mac content-analysis output CSVs. Accordingly, no exact Mac scaling medians or named top-word/topic findings are asserted in the report.
