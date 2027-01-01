"""Offline Crossref contract tests. Run with python -B -S scripts/test_literature.py."""
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit

import literature as lib


EXAMPLE = {
    "DOI": "10.1234/Ab(2)",
    "type": "journal-article",
    "title": ["<i>Example</i> A &amp; B"],
    "author": [{"given": "A.", "family": "Lee"}, {"name": "Example Group"}],
    "container-title": ["Example Journal"],
    "published-print": {"date-parts": [[2020, 3]]},
    "published-online": {"date-parts": [[2019, 12, 1]]},
}


class LiteratureTests(unittest.TestCase):
    def test_search_and_count(self):
        with patch.object(lib, "_read", return_value={"items": [EXAMPLE, EXAMPLE]}) as read:
            answer = lib.search("A+B & 纤维", 1)
        self.assertEqual(answer["status"], "ok")
        self.assertEqual(len(answer["results"]), 1)
        row = answer["results"][0]
        self.assertEqual(row["journal"], "Example Journal")
        self.assertEqual(row["authors"], ["A. Lee", "Example Group"])
        url = urlsplit(read.call_args.args[0])
        self.assertEqual((url.scheme, url.netloc), ("https", "api.crossref.org"))
        self.assertEqual(parse_qs(url.query), {"query.bibliographic": ["A+B & 纤维"], "rows": ["1"]})
        json.dumps(answer)

    def test_local_checks_and_doi_punctuation(self):
        with patch.object(lib, "_read", return_value=EXAMPLE) as read:
            answer = lib.verify("(https://doi.org/10.1234/Ab%282%29).", "EXAMPLE A & B.", 2019)
            self.assertEqual(answer["checks"], {"title": "match", "year": "ambiguous"})
            self.assertEqual(answer["record"]["years"], {"published-online": 2019, "published-print": 2020})
            answer = lib.verify("DOI: 10.1234/AB(2)。", "private comparison only", "2024")
            self.assertEqual(answer["checks"], {"title": "mismatch", "year": "mismatch"})
            self.assertEqual([c.args[0] for c in read.call_args_list], [lib.API + "/10.1234/ab%282%29"] * 2)
            self.assertNotIn("private comparison", json.dumps(answer))

    def test_distinguish_missing_fields(self):
        work = {"DOI": "10.1234/a", "created": {"date-parts": [[1999]]}}
        with patch.object(lib, "_read", return_value=work):
            answer = lib.verify(work["DOI"], "A", 1999)
            self.assertEqual(answer["checks"], {"title": "not_reported", "year": "not_reported"})
            self.assertEqual(answer["record"]["journal"], "未报告")
            self.assertEqual(lib.verify(work["DOI"])["checks"]["title"], "not_requested")
            self.assertEqual(lib.verify("10.1234/b")["status"], "invalid_response")

    def test_matching_year_and_distinct_chemical_symbols(self):
        work = dict(EXAMPLE, title=["CO and N"], **{"published-print": {"date-parts": [[2019]]}})
        with patch.object(lib, "_read", return_value=work):
            answer = lib.verify(work["DOI"], "CO and N+", 2019)
            self.assertEqual(answer["checks"], {"title": "mismatch", "year": "match"})

    def test_bad_inputs_make_no_requests(self):
        with patch.object(lib, "_read") as read:
            for bad in ["", "not a DOI", "https://example.com/10.1234/A", "10.1234/a b",
                        "10.1234/../works", "10.1234/a\nb"]:
                self.assertEqual(lib.verify(bad)["status"], "invalid_input")
            self.assertEqual(lib.verify("10.1234/a", year="2020a")["status"], "invalid_input")
            for query, n in [("", 3), ("a\nb", 3), ("a", 0), ("a", 21), ("a", True), ("a"*301, 5)]:
                self.assertEqual(lib.search(query, n)["status"], "invalid_input")
            read.assert_not_called()

    def test_failures_and_empty_results(self):
        for error, expected in [
            (HTTPError(lib.API, 404, "", {}, None), "not_found"),
            (HTTPError(lib.API, 429, "", {}, None), "unavailable"),
            (TimeoutError(), "unavailable"),
            (ValueError(), "invalid_response"),
        ]:
            with patch.object(lib, "_read", side_effect=error):
                self.assertEqual(lib.verify("10.1234/a")["status"], expected)
        with patch.object(lib, "_read", return_value={"items": []}):
            self.assertEqual(lib.search("x")["results"], [])
        with patch.object(lib, "_read", return_value={"items": None}):
            self.assertEqual(lib.search("x")["status"], "invalid_response")


if __name__ == "__main__":
    unittest.main()
