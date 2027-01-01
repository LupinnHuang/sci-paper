"""SCI Paper local tools. Only search_literature and verify_doi contact Crossref."""
from collections import Counter
from functools import lru_cache
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

import literature
import wording

ROOT = Path(__file__).resolve().parents[1]
VERSION = json.loads((ROOT / ".codex-plugin/plugin.json").read_text(encoding="utf-8"))["version"]
TOPICS = ("hsi", "particles", "optics", "vibration", "quant", "physics", "chemistry")
JOURNALS = ("none", "AC", "JP", "SA", "VS", "AP", "AN", "JA", "JO", "O")
GUIDES = ("writing", "evidence", "language", "publication", "templates")
TOOLS = {}


def string(label, *, limit=300, choices=None):
    spec = {"type": "string", "description": label, "maxLength": limit}
    if choices:
        spec["enum"] = list(choices)
    return spec


def obj(fields, required=()):
    return {"type": "object", "properties": fields, "required": list(required),
            "additionalProperties": False}


def array(items):
    return {"type": "array", "items": items, "minItems": 1, "maxItems": 200}


def tool(description, fields, required=(), *, online=False):
    def register(fn):
        TOOLS[fn.__name__] = (fn, {
            "name": fn.__name__, "description": description,
            "inputSchema": obj(fields, required),
            "annotations": {"readOnlyHint": True, "destructiveHint": False,
                            "openWorldHint": online, "idempotentHint": True},
        })
        return fn
    return register


def validate(value, schema, key="arguments"):
    kind = schema["type"]
    if kind == "object":
        if not isinstance(value, dict):
            raise ValueError(f"{key} 需要对象")
        missing = set(schema["required"]) - value.keys()
        extra = value.keys() - schema["properties"].keys()
        if missing or extra:
            raise ValueError(f"{key} 缺少 {sorted(missing)}，多出 {sorted(extra)}")
        for name, item in value.items():
            if name in schema["required"] and isinstance(item, str) and not item.strip():
                raise ValueError(f"{name} 不能为空")
            validate(item, schema["properties"][name], name)
    elif kind == "string":
        if not isinstance(value, str) or len(value) > schema["maxLength"]:
            raise ValueError(f"{key} 须为长度不超过 {schema['maxLength']} 的字符串")
        if "enum" in schema and value not in schema["enum"]:
            raise ValueError(f"{key} 可选 {', '.join(schema['enum'])}")
    elif kind == "array":
        if not isinstance(value, list) or not schema["minItems"] <= len(value) <= schema["maxItems"]:
            raise ValueError(f"{key} 需要非空列表，最多 200 项")
        for item in value:
            validate(item, schema["items"], key)
    elif kind == "integer":
        if type(value) is not int or not schema["minimum"] <= value <= schema["maximum"]:
            raise ValueError(f"{key} 应为 {schema['minimum']} 至 {schema['maximum']} 的整数")
    elif kind == "boolean" and type(value) is not bool:
        raise ValueError(f"{key} 应为布尔值")


@lru_cache(maxsize=1)
def bank():
    return list(wording.load_rows())


LIMIT = {"type": "integer", "minimum": 1, "maximum": 20, "default": 5}


@tool("本地查学术词形、搭配和英文句型。支持中文用途、英文、编号和栏目。未命中不表示用法有误。",
      {"query": string("如 研究缺口、spectra、S110"), "limit": LIMIT,
       "kind": string("默认 all，也可只查词或句型", choices=wording.KINDS),
       "section": string("可选栏目，如审稿回复")})
def lookup_wording(query="", limit=5, kind="all", section=""):
    rows = wording.lookup(bank(), query, kind, section)
    result = []
    for row in rows[:limit]:
        keys = (["id", "section", "purpose", "frame", "condition"] if row[0].startswith("S")
                else ["id", "section", "headword", "meaning", "forms", "collocations"])
        result.append(dict(zip(keys, row)))
    return {"count": len(rows), "results": result,
            "note": "编号属于内置库。按语法、语境和证据使用，句型中的方括号需要替换。"}


@tool("查阅本地写作、语言、证据、出版返修和模板指南。不传 section 可先看目录。",
      {"guide": string("publication 包括引文核验、期刊适配、审稿回复", choices=GUIDES),
       "section": string("小节名、中文关键词或研究方向代码")}, ["guide"])
def writing_guide(guide, section=""):
    text = (ROOT / "references" / (guide + ".md")).read_text(encoding="utf-8")
    parts = re.split(r"(?m)^## ", text)
    sections = dict(p.partition("\n")[::2] for p in parts[1:])
    key = section.strip().casefold()
    selected = {k: v.strip() for k, v in sections.items() if key and key in k.casefold()}
    return {"file": f"references/{guide}.md", "index": list(sections), "sections": selected}


PROFILE = {"topic": string("研究方向代码", choices=TOPICS),
           "journal": string("可选期刊代码，默认 none。以现行官方要求为准。", choices=JOURNALS)}


def workbook(*args):
    node = shutil.which("node")
    if node is None:
        raise ValueError("该工具需要 Node.js 18+，也可从 assets 离线模板网页生成。")
    result = subprocess.run([node, str(ROOT / "scripts/sci.cjs"), *args], cwd=ROOT,
                            capture_output=True, encoding="utf-8", timeout=12)
    if result.returncode:
        raise ValueError("模板生成失败。请检查 Node.js 版本和模板库完整性。")
    return result.stdout.strip()


@tool("给出研究方向、证据检查与模板期刊索引。未指定方向时列出代码。刊规须另查官网。", PROFILE)
def journal_brief(topic="", journal="none"):
    if not topic:
        return {"profiles": workbook("list")}
    return {"brief": workbook("brief", topic, "--journal", journal),
            "note": "模板索引仅用于起草。投稿前核对官方作者指南、文章类型和日期。"}


@tool("按方向生成只读 Markdown 空白论文模板，避免把模板中的示例当成已做的实验。",
      {**PROFILE, "english": {"type": "boolean"}, "theory": {"type": "boolean"},
       "model": {"type": "boolean"}, "si": {"type": "boolean"}}, ["topic"])
def paper_template(topic, journal="none", english=False, theory=True, model=True, si=True):
    flags = [flag for flag, take in (("--english", english), ("--no-theory", not theory),
                                    ("--no-model", not model), ("--no-si", not si)) if take]
    return {"markdown": workbook("template", topic, "--journal", journal, *flags),
            "note": "空白范本仅供改写。Word、LaTeX 可由 scripts/sci.cjs 或离线网页另存。"}


@tool("用公开关键词检索 Crossref 书目。勿输入未发表内容或审稿意见。返回记录不可当作全文证据。",
      {"query": string("仅限适合公开的检索词"), "limit": LIMIT}, ["query"], online=True)
def search_literature(query, limit=5):
    return literature.search(query, limit)


@tool("仅向 Crossref 发送一个 DOI，在本机比对标题和年份。需读 checks 并回到原文核对论据。",
      {"doi": string("DOI 或 doi.org 链接", limit=512),
       "title": string("待比对的文献题名", limit=3000), "year": string("四位年份", limit=4)},
      ["doi"], online=True)
def verify_doi(doi, title="", year=""):
    return literature.verify(doi, title, year)


@tool("本地检查英文稿件文本的字数、占位符、数字式引文、TeX 引用和重复 DOI。未识别项须人工核对。",
      {"text": string("含参考文献的正文纯文本、Markdown 或 TeX，不传文件路径", limit=250000)}, ["text"])
def audit_manuscript(text):
    from manuscript import audit
    return audit(text)


@tool("本地比较改稿前后数值、单位、措辞和引文的变化，提示需要逐项核实的差异。",
      {"before": string("原文", limit=100000), "after": string("修改后文本", limit=100000)},
      ["before", "after"])
def compare_revision(before, after):
    from manuscript import compare
    return compare(before, after)


ID = string("原始编号，复合意见分项编号，如 R1.2b", limit=80)
REPLY = obj({"id": ID, "status": string("已修改、拟修改或保留原稿", choices=("revised", "planned", "retained")),
             "response": string("给审稿人的实际答复", limit=12000),
             "location": string("实际修改的稿件位置或段首短语", limit=800),
             "basis": string("回答依据或保留原方案的理由", limit=2000)}, ["id", "status"])


@tool("本地核对审稿意见编号覆盖、重复、缺少依据或修改位置以及拟做事项。不能替代对照修订稿。",
      {"expected": array(ID), "replies": {**array(REPLY), "minItems": 0}}, ["expected", "replies"])
def review_tracker(expected, replies):
    ids = [item.strip() for item in expected]
    if any(not item for item in ids) or len(set(ids)) != len(ids):
        raise ValueError("原始编号须非空且唯一，复合问题请分别编号。")
    counts = Counter(row["id"].strip() for row in replies)
    issues = []
    for row in replies:
        reasons = []
        if not row.get("response", "").strip():
            reasons.append("缺少直接答复")
        if not row.get("basis", "").strip():
            reasons.append("缺少依据或理由")
        if row["status"] == "revised" and not row.get("location", "").strip():
            reasons.append("已改项未定位")
        if row["status"] == "planned":
            reasons.append("尚未完成，不写成已修改")
        if reasons:
            issues.append({"id": row["id"].strip(), "reasons": reasons})
    return {"expected_count": len(ids), "covered_count": sum(i in counts for i in ids),
            "missing": [i for i in ids if i not in counts],
            "unexpected": [i for i in counts if i not in ids],
            "duplicates": [i for i, n in counts.items() if n > 1], "follow_up": issues,
            "note": "仅检查编号和填报情况。答复内容、证据和修改位置仍需逐条回读。"}


def call_tool(params):
    name = params.get("name")
    if not isinstance(name, str) or name not in TOOLS:
        raise ValueError("未知工具")
    fn, spec = TOOLS[name]
    args = params.get("arguments", {})
    try:
        validate(args, spec["inputSchema"])
        output = fn(**args)
        is_error = output.get("status", "ok") != "ok"
    except ValueError as exc:
        output, is_error = {"error": str(exc)}, True
    except (OSError, subprocess.SubprocessError):
        output, is_error = {"error": "无法读取内置资源或启动工具。请核对安装和运行环境。"}, True
    return {"content": [{"type": "text", "text": json.dumps(output, ensure_ascii=False)}],
            "isError": is_error}


def dispatch(req):
    def error(code, message, ident=None):
        return {"jsonrpc": "2.0", "id": ident, "error": {"code": code, "message": message}}

    if not isinstance(req, dict) or req.get("jsonrpc") != "2.0" or not isinstance(req.get("method"), str):
        return error(-32600, "Invalid Request")
    if "id" not in req:
        return None
    ident, method, params = req["id"], req["method"], req.get("params", {})
    if type(ident) not in (str, int):
        return error(-32600, "Invalid request id")
    if not isinstance(params, dict):
        return error(-32602, "Expected object parameters", ident)
    if method == "initialize":
        requested = params.get("protocolVersion")
        supported = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
        result = {"protocolVersion": requested if requested in supported else supported[0],
                  "capabilities": {"tools": {}},
                  "serverInfo": {"name": "sci-writing", "version": VERSION}}
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": [meta for _, meta in TOOLS.values()]}
    elif method == "tools/call":
        try:
            result = call_tool(params)
        except ValueError as exc:
            return error(-32602, str(exc), ident)
        except Exception:
            # Avoid writing excerpts from confidential drafts to logs or tracebacks.
            return error(-32603, "Local tool failed. Check inputs and installation.", ident)
    else:
        return error(-32601, "Method not found", ident)
    return {"jsonrpc": "2.0", "id": ident, "result": result}


def main():
    for line in sys.stdin.buffer:
        try:
            reply = dispatch(json.loads(line))
        except (ValueError, RecursionError):
            reply = {"jsonrpc": "2.0", "id": None,
                     "error": {"code": -32700, "message": "Parse error"}}
        if reply is not None:
            sys.stdout.buffer.write((json.dumps(reply, ensure_ascii=True) + "\n").encode("ascii"))
            sys.stdout.buffer.flush()


if __name__ == "__main__":
    main()
