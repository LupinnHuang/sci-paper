"""Offline release checks, including a real UTF-8 stdio client."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch

import paper_mcp as server

ROOT = server.ROOT


def read(relative):
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


def invoke(name, **kwargs):
    result = server.call_tool({"name": name, "arguments": kwargs})
    assert not result["isError"], result
    return json.loads(result["content"][0]["text"])


class PluginTests(unittest.TestCase):
    def test_catalog(self):
        plugin = read(".codex-plugin/plugin.json")
        market = read(".agents/plugins/marketplace.json")
        entry = market["plugins"][0]
        self.assertEqual(entry["name"], plugin["name"])
        self.assertEqual((ROOT / entry["source"]["path"]).resolve(), ROOT)
        skill = ROOT / plugin["skills"] / plugin["name"] / "SKILL.md"
        self.assertIn("name: " + plugin["name"], skill.read_text(encoding="utf-8"))
        spec = read(plugin["mcpServers"])["mcpServers"]["sci-writing"]
        self.assertEqual((ROOT / spec["cwd"] / spec["args"][-1]).resolve(), Path(server.__file__))
        self.assertEqual(len(server.TOOLS), 9)
        self.assertEqual({k for k, (_, v) in server.TOOLS.items() if v["annotations"]["openWorldHint"]},
                         {"search_literature", "verify_doi"})

    def test_stdio(self):
        def request(i, method, **params):
            return {"id": i, "jsonrpc": "2.0", "method": method, "params": params}
        messages = [request(1, "initialize", protocolVersion="2025-06-18"),
                    {"jsonrpc": "2.0", "method": "notifications/initialized"},
                    request(2, "tools/list"),
                    request(3, "tools/call", name="lookup_wording",
                            arguments={"query": "研究缺口", "kind": "frames", "limit": 1}),
                    request(4, "tools/call", name="lookup_wording", arguments={"query": "S110"}),
                    request(5, "tools/call", name="missing"),
                    request(6, "ping")]
        command = read(".mcp.json")["mcpServers"]["sci-writing"]
        data = "\n".join(json.dumps(m, ensure_ascii=False) for m in messages) + "\n"
        run = subprocess.run([sys.executable, "-S", *command["args"]], input=data,
                             encoding="utf-8", cwd=ROOT, capture_output=True,
                             check=True, timeout=15)
        replies = [json.loads(s) for s in run.stdout.splitlines()]
        self.assertEqual([x["id"] for x in replies], list(range(1, 7)))
        self.assertEqual(replies[0]["result"]["protocolVersion"], "2025-06-18")
        self.assertEqual(len(replies[1]["result"]["tools"]), len(server.TOOLS))
        self.assertIn("S019", replies[2]["result"]["content"][0]["text"])
        self.assertIn("独立布样", replies[3]["result"]["content"][0]["text"])
        self.assertEqual(replies[4]["error"]["code"], -32602)
        self.assertEqual(replies[5]["result"], {})

    def test_read_only_inputs(self):
        for tool, args in (("paper_template", {"topic": "hsi", "out": "file.docx"}),
                           ("journal_brief", {"topic": "--out"}),
                           ("writing_guide", {"guide": "../README"}),
                           ("search_literature", {"query": "x", "limit": True}),
                           ("lookup_wording", {"limit": 0}),
                           ("verify_doi", {"doi": "missing"})):
            self.assertTrue(server.call_tool({"name": tool, "arguments": args})["isError"])

    def test_guides_and_revision(self):
        result = invoke("writing_guide", guide="publication", section="逐条")
        self.assertTrue(any("回复" in key for key in result["sections"]))
        audit = invoke("audit_manuscript", text="A result [3].\nReferences\n[1] Author.")
        self.assertIn("numeric", audit)
        delta = invoke("compare_revision", before="No change at 8 GPa [2].",
                       after="A change at 18 GPa [3].")
        self.assertIn("changes", delta)
        self.assertIn("18", str(delta["changes"]))

    def test_tracker(self):
        result = invoke("review_tracker", expected=["R1", "R2", "R3"],
                        replies=[{"id": "R2", "status": "planned"},
                                 {"id": "R1", "status": "revised", "basis": "Figure 1"},
                                 {"id": "R2", "status": "retained"}])
        self.assertEqual(result["missing"], ["R3"])
        self.assertEqual(result["duplicates"], ["R2"])
        self.assertIn("已改项未定位", str(result["follow_up"]))
        self.assertEqual(invoke("review_tracker", expected=["R1"], replies=[])["missing"], ["R1"])

    def test_mock_crossref(self):
        record = {"DOI": "10.1000/demo", "title": ["Reference title"]}
        with patch.object(server.literature, "_read", side_effect=[{"items": [record]}, record]) as read_api:
            found = invoke("search_literature", query="optics")
            checked = invoke("verify_doi", doi=found["results"][0]["doi"], title="Other title")
            self.assertEqual(checked["checks"]["title"], "mismatch")
            self.assertNotIn("Other", read_api.call_args.args[0])

    @unittest.skipUnless(shutil.which("node"), "optional Node.js unavailable")
    def test_profiles_and_template(self):
        self.assertIn("vibration", invoke("journal_brief")["profiles"])
        brief = invoke("journal_brief", topic="hsi", journal="AC")
        self.assertIn("Analytical Chemistry", brief["brief"])
        output = invoke("paper_template", topic="optics", si=False, english=True)["markdown"]
        self.assertNotIn("# Supporting Information", output)
        self.assertIn("Abstract", output)


if __name__ == "__main__":
    unittest.main()
