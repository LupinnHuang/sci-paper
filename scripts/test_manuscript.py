"""Run offline with python -B -S scripts/test_manuscript.py."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

from manuscript import audit, compare


def tokens(records):
    return [r["token"] for r in records]


class ManuscriptTests(unittest.TestCase):
    def test_body_and_numbered_bibliography(self):
        result = audit("We re-tested [1, 3–5].\nTODO [value]\n## References\n"
                       "[1] A. 10.1234/Test(A).\n3. B\n(3) C\n[5] D\n[8] E https://doi.org/10.1234/test(a)")
        self.assertEqual(result["words"]["count"], 4)
        self.assertEqual(tokens(result["placeholders"]), ["TODO", "[value]"])
        num = result["numeric"]
        self.assertEqual(num["status"], "checked")
        self.assertEqual(num["cited_count"], 4)
        self.assertEqual(tokens(num["missing"]), ["4"])
        self.assertEqual(num["missing"][0]["lines"], [1])
        self.assertEqual(tokens(num["uncited"]), ["8"])
        self.assertEqual(num["duplicate"][0]["lines"], [5, 6])
        self.assertEqual(result["duplicate_dois"][0]["lines"], [4, 8])
        json.dumps(result)

    def test_unknown_and_bounded_ranges(self):
        num = audit("Example [ 1, 2 ].")["numeric"]
        self.assertEqual(num["status"], "unverified")
        self.assertFalse(num["missing"])
        self.assertFalse(audit("Body.\nReferences\n1. Only")["numeric"]["uncited"])
        result = audit("Mixed [2] [5-999999] [4–1].\nReferences\n[1] A\n[2] B")
        self.assertEqual(result["numeric"]["status"], "partial")
        self.assertFalse(result["numeric"]["uncited"])
        self.assertEqual(result["skipped_ranges"][0]["count"], 2)
        self.assertEqual(audit("Nothing cited.")["numeric"]["status"], "not_detected")

    def test_tex_keys_with_external_bibliography(self):
        body = r"\citep[see][p. 3]{alpha,beta} % \cite{ignore}"
        tex = audit(body + "\n" + r"\begin{thebibliography}{10}" + "\n" +
                    r"\bibitem[Lee]{alpha} Title" + "\n" + r"\bibitem{other} Another.")["tex"]
        self.assertEqual(tokens(tex["missing"]), ["beta"])
        self.assertEqual(tokens(tex["uncited"]), ["other"])
        result = audit(body + "\n" + r"\bibliography{sources}")
        self.assertEqual(result["tex"]["status"], "external")
        self.assertFalse(result["tex"]["missing"])
        self.assertEqual(result["external_bibliography"][0]["lines"], [2])

    def test_language_and_units(self):
        result = compare("The signal may not rise by 10 µm [1].\np<0.05, 2.5 × 10−4 mol/L.",
                         "The signal falls by 10 nm [2].\np>0.05, 2.5 × 10−4 mol/L.")
        changes = result["changes"]
        self.assertEqual(tokens(changes["quantities"]["removed"]), ["10μm", "<0.05"])
        self.assertEqual(tokens(changes["quantities"]["added"]), ["10nm", ">0.05"])
        self.assertEqual(tokens(changes["qualifiers"]["removed"]), ["may", "not"])
        self.assertEqual(tokens(changes["direction"]["removed"]), ["rise"])
        self.assertEqual(tokens(changes["citations"]["added"]), ["number 2"])
        self.assertNotIn("The signal", json.dumps(result))

    def test_counts_and_reference_exclusion(self):
        before = "About 2 mg [1].\nOnly 2 mg [1].\nReferences\n[1] Title 2020."
        after = "About 2mg [1].\nReferences\n[1] Title 2021."
        changes = compare(before, after)["changes"]
        self.assertFalse(changes["quantities"]["added"])
        self.assertEqual(changes["quantities"]["removed"][0]["difference"], 1)
        self.assertEqual(changes["citations"]["removed"][0]["lines"], [1, 2])
        self.assertTrue(compare("5 m s", "5 ms")["changes"]["quantities"]["added"])
        same = compare("5 μm", "5 µm")["changes"]
        self.assertFalse(any(v for group in same.values() for v in group.values()))

    def test_cli(self):
        path = Path(__file__).resolve()
        command = [sys.executable, "-B", "-S", str(path.with_name("manuscript.py"))]
        for args in (["audit", str(path)], ["compare", str(path), str(path)]):
            output = subprocess.check_output(command + args, encoding="utf-8")
            self.assertEqual(json.loads(output)["status"], "ok")


if __name__ == "__main__":
    unittest.main()
