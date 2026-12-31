import csv
import tempfile
import unittest
from pathlib import Path

from textanalytics.core import scan_serial
from textanalytics.outputs import write_analysis_outputs

FIXTURE = Path(__file__).parent / "fixtures" / "tiny_arxiv.jsonl"


class OutputTests(unittest.TestCase):
    def test_output_files_are_created(self):
        counts = scan_serial(str(FIXTURE), sample_docs=8)
        with tempfile.TemporaryDirectory() as tmp:
            write_analysis_outputs(counts, tmp, "serial", 1, 0.01, 8)
            out = Path(tmp)
            expected = ["word_counts_by_field.csv", "phrase_counts_by_field.csv", "word_counts_by_year.csv", "phrase_counts_by_year.csv",
                        "year_totals.csv", "field_totals.csv", "fastest_growing_terms.csv", "tfidf_by_field.csv",
                        "run_metadata.json"]
            for name in expected:
                self.assertTrue((out / name).exists(), name)
            with (out / "word_counts_by_field.csv").open(encoding="utf-8", newline="") as handle:
                rows = list(csv.DictReader(handle))
            self.assertGreater(len(rows), 0)


if __name__ == "__main__":
    unittest.main()
