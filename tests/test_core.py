import unittest
from pathlib import Path

from textanalytics.core import scan_multiprocessing, scan_serial, tokenize, get_year

FIXTURE = Path(__file__).parent / "fixtures" / "tiny_arxiv.jsonl"


class TextAnalyticsTests(unittest.TestCase):
    def test_tokenize_removes_stopwords(self):
        result = tokenize("The neural network learns from scientific data")
        self.assertEqual(result, ["neural", "network", "learns", "scientific", "data"])

    def test_year_parser(self):
        self.assertEqual(get_year({"versions": [{"created": "Mon, 03 Jun 2019 10:00:00 GMT"}]}), 2019)
        self.assertEqual(get_year({"update_date": "2021-04-03"}), 2021)

    def test_multiprocessing_matches_serial(self):
        serial = scan_serial(str(FIXTURE), sample_docs=0)
        parallel = scan_multiprocessing(str(FIXTURE), workers=2, sample_docs=0)
        self.assertEqual(serial.word_field, parallel.word_field)
        self.assertEqual(serial.phrase_field, parallel.phrase_field)
        self.assertEqual(serial.word_year, parallel.word_year)
        self.assertEqual(serial.phrase_year, parallel.phrase_year)
        self.assertEqual(serial.year_docs, parallel.year_docs)
        self.assertEqual(serial.year_tokens, parallel.year_tokens)
        self.assertEqual(serial.field_docs, parallel.field_docs)
        self.assertEqual(serial.records_valid, parallel.records_valid)


if __name__ == "__main__":
    unittest.main()
