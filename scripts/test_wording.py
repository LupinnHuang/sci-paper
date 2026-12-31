"""Run with python -B -S scripts/test_wording.py. No PDF files or packages needed."""
from collections import Counter
import subprocess
import sys
import unittest
from build_wording import PAGE, rendered
from wording import ROOT, load_rows, lookup


class WordingTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = list(load_rows())

    def test_coverage(self):
        words = [r for r in self.rows if r[0][0] in "AT"]
        frames = [r for r in self.rows if r[0][0] == "S"]
        self.assertGreaterEqual(len(set(r[2].lower() for r in words)), 623)
        self.assertGreaterEqual(len(frames), 150)
        self.assertEqual(len({r[3] for r in frames}), len(frames))
        for r in frames:
            self.assertIn("[", r[3])
            self.assertEqual(r[3].count("["), r[3].count("]"))
        pairs = Counter(t.strip().lower() for r in words for t in r[5].split(","))
        self.assertGreaterEqual(len(pairs), 3108)
        self.assertNotIn("", pairs)
        self.assertEqual([t for t, n in pairs.items() if n > 1], [])

    def test_queries(self):
        for term, first in (("conduct an analysis", "A121"), ("analysed", "A121"),
                            ("highly correlated", "A203"), ("validate", "A130"),
                            ("spectra", "T001"), ("PCA", "T333"), ("置信区间", "T222"),
                            ("数据泄露", "T245"), ("没有显著差异", "S071"),
                            ("无显著差异", "S071"), ("s110", "S110")):
            with self.subTest(term=term):
                self.assertEqual(lookup(self.rows, term)[0][0], first)
        self.assertEqual(lookup(self.rows, "zzznomatch"), [])
        self.assertEqual(lookup(self.rows, "S110", "words"), [])
        self.assertEqual(lookup(self.rows, "研究缺口", "frames")[0][0], "S019")
        self.assertEqual(lookup(self.rows, "研究局限性", "frames")[0][0], "S109")
        self.assertEqual(lookup(self.rows, "图注", "frames")[0][0], "S093")
        self.assertEqual(lookup(self.rows, "", "frames", "审稿回复")[0][0], "S136")
        self.assertIn("独立布样", lookup(self.rows, "S110")[0][2])

    def test_offline_html(self):
        page = PAGE.read_text(encoding="utf-8")
        self.assertEqual(rendered(), page)
        for external in ("<script src=", "fetch(", "XMLHttpRequest", "<iframe"):
            self.assertNotIn(external, page)

    def test_standalone_cli(self):
        def cli(*args):
            return subprocess.run([sys.executable, "-B", "-S", "-X", "utf8",
                                   str(ROOT / "scripts/wording.py"), *args],
                                  cwd=ROOT.parent, capture_output=True, encoding="utf-8")
        result = cli("研究缺口", "--kind", "frames", "--limit", "1")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("[S019]", result.stdout)
        self.assertNotIn("[S020]", result.stdout)
        self.assertIn("使用条件", result.stdout)
        self.assertIn("A121", cli("conduct an analysis").stdout)
        self.assertEqual(cli("--limit", "0", "data").returncode, 2)
        self.assertIn("pypdfium2", cli("--pdf-dir", ".", "data").stderr)


if __name__ == "__main__":
    unittest.main()
