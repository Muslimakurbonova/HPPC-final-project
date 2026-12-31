# What Does Science Write About? Text Analytics with MapReduce

**HPPC 2026 - Course project topic 6**  
**Students:** Qurbonova Muslimaxon (MDS 1005) and Ashurboyeva Matluba (MDS 1042)

## 1. Project goal

This project studies changes in research vocabulary across arXiv subject categories and years. It analyzes metadata abstracts rather than downloading article PDFs. The main computational task is a MapReduce aggregation: each worker counts words and adjacent two-word phrases locally, then the partial dictionaries are merged.

The implementation compares:

1. **Serial Python** - reference baseline.
2. **Python multiprocessing** - independent byte ranges are mapped by worker processes and combined by the parent process.
3. **MPI with mpi4py** - independent byte ranges are mapped by MPI ranks; local counters are gathered and reduced on rank zero.

TF-IDF is computed on a reproducible reservoir sample of abstracts after the MapReduce count stage. Performance benchmarking focuses on the counting stage so the serial, multiprocessing and MPI measurements compare the same workload.

## 2. Dataset

Use the `arxiv-metadata-oai-snapshot.json` file from the [Cornell University arXiv dataset on Kaggle](https://www.kaggle.com/datasets/Cornell-University/arxiv). The file is newline-delimited JSON: one paper record per line. Relevant fields include `id`, `title`, `abstract`, `categories`, `versions`, and `update_date`.

1. Sign in to Kaggle.
2. Open the dataset page linked above.
3. Download the metadata snapshot only (do not download full-text PDFs).
4. Place `arxiv-metadata-oai-snapshot.json` in this repository's `data/` directory.
5. Do **not** commit the full dataset to GitHub; it is large. Add only the README and code to the repository.

The small file at `tests/fixtures/tiny_arxiv.jsonl` is **synthetic test data** for correctness tests. It is not the research dataset and must not be presented as scientific evidence.

## 3. Environment setup

### Windows PowerShell (recommended local setup)

Install Python 3.10 or newer. Then open PowerShell in the project directory:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .[dev]
```

For MPI, install an MPI runtime supported by your operating system. One pip-based option supported by the mpi4py project is:

```powershell
python -m pip install mpi4py mpich
```

Close and reopen the terminal if the MPI executable is not found, then check:

```powershell
mpiexec -n 2 python -c "from mpi4py import MPI; print(MPI.Get_library_version())"
```

If your laptop is Windows and MPI setup is taking too long, complete the serial and multiprocessing local runs, then run MPI and the scaling study in Google Colab (Linux). Report the actual platform used for each result; do not label a Colab result as a laptop result.

### Conda alternative

```bash
conda env create -f environment.yml
conda activate arxiv-text-analytics
```

### Linux / macOS

Install an MPI implementation such as MPICH or Open MPI using your platform's package manager, then:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
mpiexec -n 2 python -c "from mpi4py import MPI; print(MPI.Get_library_version())"
```

## 4. Run the analysis

Use `data/arxiv-metadata-oai-snapshot.json` as the input path.

### Serial baseline

```bash
python -m textanalytics.cli run --input data/arxiv-metadata-oai-snapshot.json --out outputs/serial --method serial
```

### Multiprocessing version (example: 4 processes)

```bash
python -m textanalytics.cli run --input data/arxiv-metadata-oai-snapshot.json --out outputs/multiprocessing --method multiprocessing --workers 4
```

### MPI version (example: 4 ranks)

```bash
mpiexec -n 4 python -m textanalytics.cli run --input data/arxiv-metadata-oai-snapshot.json --out outputs/mpi --method mpi
```

On Windows Open MPI, if launching MPI in a terminal as an administrator or root-owned environment requires special flags, consult the MPI runtime documentation. Do not use root-allow flags on a normal personal laptop unless required by the runtime.

### Generated analysis files

Every complete run writes:

| File | Meaning |
|---|---|
| `word_counts_by_field.csv` | Word counts for each primary arXiv subject category |
| `phrase_counts_by_field.csv` | Adjacent two-word phrase counts by primary category |
| `word_counts_by_year.csv` | Word counts grouped by first-version year |
| `phrase_counts_by_year.csv` | Adjacent two-word phrase counts grouped by year |
| `year_totals.csv` | Papers and filtered token totals by year |
| `field_totals.csv` | Number of usable abstracts by primary category |
| `tfidf_by_field.csv` | Top mean TF-IDF terms by category, based on a sampled corpus |
| `fastest_growing_terms.csv` | Terms with the largest increase in normalized frequency |
| `run_metadata.json` | Method, workers, time, record counts and analysis definitions |

The default TF-IDF sample contains at most 4,000 abstracts. Change it with `--tfidf-sample`. The word and phrase count CSVs use the full input file; TF-IDF uses only this reproducible bounded sample to limit memory use.

## 5. Correctness check

The unit test checks that multiprocessing counts exactly match the serial baseline on the small fixture:

```bash
python -m unittest discover -s tests -v
```

To compare actual output directories after a full-data run:

```bash
python scripts/compare_outputs.py outputs/serial outputs/multiprocessing
python scripts/compare_outputs.py outputs/serial outputs/mpi
```

The comparison checks the word, phrase, year and document-count CSV files. TF-IDF output is not compared because each execution method constructs its own bounded sample; the parallel count results must be identical.

## 6. Strong and weak scaling

The benchmark program creates deterministic prefix subsets before timing, then measures only the text-counting work. It writes the raw repeated measurements to CSV. Use identical dataset snapshots and configuration where possible on both platforms.

### Laptop

```bash
python -m textanalytics.benchmark --input data/arxiv-metadata-oai-snapshot.json --platform laptop --workers 1,2,4 --strong-records 50000 --weak-records-per-worker 20000 --repeats 3 --out outputs/laptop_scaling
```

### Google Colab

1. Open Google Colab and clone this repository into `/content`.
2. Install an MPI runtime and dependencies:

```python
!apt-get -qq update && apt-get -qq install -y mpich
!pip -q install -e .[dev]
```

3. Upload or mount the same `arxiv-metadata-oai-snapshot.json` file.
4. Run the benchmark (adjust worker counts to the CPU resources actually available):

```python
!python -m textanalytics.benchmark --input /content/arxiv-metadata-oai-snapshot.json --platform colab --workers 1,2 --strong-records 50000 --weak-records-per-worker 20000 --repeats 3 --out outputs/colab_scaling
```

The program writes raw repeated measurements to `strong_scaling.csv` and `weak_scaling.csv`, and median summaries to `strong_scaling_summary.csv` and `weak_scaling_summary.csv`. If a platform does not have four available workers, use the same supported count set for both the strong and weak experiment and document the limitation. Do not invent missing measurements.

### Definitions

- **Strong scaling:** fixed number of records; increase the number of workers. Speedup = serial median time / parallel run time. Efficiency = speedup / worker count.
- **Weak scaling:** increase the record count in proportion to the number of workers, keeping records per worker approximately constant. The CSV reports weak efficiency relative to the first multiprocessing run.
- Each configuration is repeated; report medians and discuss variation. CSV files retain every measured repeat.

### Generate charts after the real runs

```bash
python scripts/plot_results.py --analysis outputs/serial --scaling outputs/laptop_scaling --out outputs/figures
```

The script writes top-word, top-category, normalized-growth and scaling-runtime PNG charts for the report and presentation. For a cloud-only run, point `--scaling` to the Colab scaling folder.

## 7. Interpretation rules

- The first version creation year is used when available; `update_date` is the fallback.
- Each paper is assigned to its first listed category (primary category) for grouped outputs.
- Tokenization is lowercase and removes a custom list of common English and generic academic words.
- Phrases are adjacent bigrams after stop-word removal.
- TF-IDF is a sampled-corpus estimate, not a full-corpus TF-IDF matrix.
- The fastest-growing-terms output compares average token frequency per million filtered tokens in the latest three available years against the preceding three available years. Terms with fewer than eight occurrences across the two windows are excluded. This is a relative-frequency comparison, not proof that a research area is important or causal.
- The benchmark measures parsing, tokenization, local counting and merge/reduction. It excludes CSV writing and the TF-IDF post-processing stage.

## 8. GitHub and repeatability

1. Register the group and topic 6 in the shared course form (the handout says each topic is limited to at most two groups). Create a GitHub repository named `arxiv-text-analytics-hppc`.
2. Copy the project code, tests, `README.md`, `Dockerfile`, and `environment.yml` into it.
3. Do not upload the large metadata snapshot or personal Kaggle API token.
4. (Optional) Rebuild the proposal/report/presentation files with `python -m pip install -e .[docs]` followed by `python scripts/build_submission_docs.py`. Push the repository and confirm that the GitHub Actions test passes.
5. If the repository is private, invite the lecturer account `@shahb0z` with the access specified in the course handout. If it is public, ensure the lecturer can open it.
6. Include the final GitHub URL in the LMS submission.

### Docker quick test

```bash
docker build -t arxiv-text-analytics-hppc .
docker run --rm arxiv-text-analytics-hppc
```

The image installs MPICH and runs the automatic correctness tests. For a full dataset run, mount your local `data/` directory and override the container command as appropriate for your platform.

## 9. Submission checklist

- [ ] One-page proposal with data, plan and individual responsibilities.
- [ ] Serial baseline run and correctness evidence.
- [ ] Multiprocessing and MPI run commands plus outputs.
- [ ] `strong_scaling.csv` and `weak_scaling.csv` from the laptop.
- [ ] `strong_scaling.csv` and `weak_scaling.csv` from Colab/Kaggle.
- [ ] Output CSVs and charts generated from the real arXiv snapshot.
- [ ] GitHub repository, environment file or Dockerfile, automatic test and this README.
- [ ] Presentation of no more than 8 slides for a 10-minute talk.
- [ ] Both team members can explain the design and answer questions.

## References

1. Cornell University. *arXiv Dataset*. Kaggle. https://www.kaggle.com/datasets/Cornell-University/arxiv
2. arXiv. *Bulk Data Access*. https://info.arxiv.org/help/bulk_data.html
3. mpi4py documentation. *Installation and MPI for Python*. https://mpi4py.github.io/mpi4py/stable/html/install.html
4. scikit-learn documentation. *TfidfVectorizer*. https://scikit-learn.org/stable/modules/generated/sklearn.feature_extraction.text.TfidfVectorizer.html


## Final experiment evidence update (31 Dec 2026)

See `evidence/` in the submission bundle for the uploaded Colab strong/weak scaling CSVs and the Mac direct-run summary. The report intentionally distinguishes the Mac one-run 20,000-record CLI timings from the repeated Colab scaling benchmark. Mac scaling CSVs and content-analysis CSVs were generated on the laptop but were not part of the uploaded evidence ZIP for this update. Do not claim specific top words or topics until those output CSVs are attached and reviewed.
