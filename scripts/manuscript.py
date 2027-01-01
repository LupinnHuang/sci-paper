"""Read-only consistency checks for English manuscripts, with no network calls."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
import sys

MAX_RANGE = 100
MAX_REFERENCES = 10000
SHOW = 25
REFS = re.compile(r"^(?:#{1,6}\s*)?(?:\d+\.?\s+)?(?:references|bibliography|literature cited)\s*[:：]?$", re.I)
END = re.compile(r"^(?:#{1,6}\s*)?(?:appendi[xc]|supplementary|supporting information|acknowledg|figure captions)", re.I)
ENTRY = re.compile(r"^(?:\[(\d{1,6})\]|\((\d{1,6})\)|(\d{1,6})[.)](?=\s|$))")
BRACKETS = re.compile(r"\[[ \t]*([0-9][0-9 ,;–—\-−\t]{0,500})\]")
DOI = re.compile(r"\b10\.[0-9]{4,9}/[^\s<>\"“”，。；]{1,512}", re.I)
TEX_CITE = re.compile(r"\\(?:[a-zA-Z]*cite[tp]?)\*?\s*(?:\[[^\]]{0,200}\]\s*){0,2}\{([^{}]{1,2000})\}")
BIBITEM = re.compile(r"\\bibitem\s*(?:\[[^\]]{0,300}\]\s*)?\{([^{}]{1,200})\}")
TEX_SOURCE = re.compile(r"\\(?:bibliography|addbibresource|printbibliography)\b")
PLACEHOLDER = re.compile(
    r"\b(?:TODO|TBD|FIXME|XXX+|TK|INSERT HERE|CITATION NEEDED|TO BE ADDED)\b"
    r"|\[(?:xx|insert|add|replace|enter|citation needed|ref|reference|value|number|unit|method|condition|"
    r"sample size|estimate|outcome|quantity|author|year|title|finding|result|location|figure|table|"
    r"upper|lower|group [ab])(?:\b[^\]\n]{0,60})?\]|\[\s*(?:\?+|\.{3}|…)?\s*\]"
    r"|\{\{[^{}\n]{1,60}\}\}|待补充|待核实|待填写|待插入", re.I)
WORD = re.compile(r"[A-Za-z]+(?:[-'’][A-Za-z]+)*")
NUM = (r"(?:[<>≤≥=≈±~!]{1,2}\s*)?[+−-]?(?:\d{1,3}(?:,\d{3})+|\d+|\.\d+)"
       r"(?:\.\d+)?(?:[eE][+−-]?\d+|\s*[×x]\s*10\s*\^?[+−-]?\d+)?")
UNIT = (r"(?:%|‰|°[CF]?|[fpnuμµmkMGTcda]?(?:m(?:ol)?|s|g|L|l|K|Hz|Pa|W|V|A|J|N|eV|rad|F|Ω)"
        r"|h|min|rpm|ppm|ppb|dB|Da|years?|days?|hours?|minutes?|seconds?|fold|percentage points?)"
        r"(?:\^?\{?[−-]?[123]\}?|[⁻¹²³]+)?(?![a-zA-Z])")
QUANTITY = re.compile(r"(?:(?<![\w.])|(?=[<>≤≥=≈±~!]))" + NUM + rf"(?:[ \t]*{UNIT}(?:[ /·]+{UNIT}){{0,3}})?")
DIRECTION = re.compile(r"\b(?:increas\w*|decreas\w*|ris(?:e|es|ing)|rose|risen|fell|fall\w*|"
                       r"higher|lower|more|less|greater|fewer|larger|smaller|better|worse|"
                       r"positive(?:ly)?|negative(?:ly)?|above|below|from|to|by|versus|than)\b", re.I)
QUALIFIER = re.compile(r"\b(?:no|not|never|none|without|neither|nor|only|except|within|outside|"
                       r"may|might|could|would|must|cannot|can|should|will|all|some|any|"
                       r"at least|at most|up to|approximately|about|unlikely|likely|significant(?:ly)?|"
                       r"nonsignificant|suggest\w*|indicat\w*|confirm\w*|prov(?:e|ed|es|en)|"
                       r"demonstrat\w*|establish\w*|caus\w*|[a-z]+n['’]t)\b", re.I)


def _items(index, keys, other=None):
    """Bound result size and retain the actual number of occurrences."""
    items = []
    for key in sorted(keys, key=lambda k: (index[k][0], k.zfill(6) if k.isdecimal() else k))[:SHOW]:
        item = {"token": key[:120], "lines": sorted(set(index[key]))[:10], "count": len(index[key])}
        if other is not None:
            item["difference"] = item["count"] - len(other.get(key, ()))
        items.append(item)
    return items


def _numbers(group):
    result = []
    for chunk in re.split("[,;]", group):
        parts = re.split(r"[-–—−]", chunk.strip())
        if len(parts) not in (1, 2) or not all(re.fullmatch(r" *[0-9]{1,6} *", p) for p in parts):
            return None
        first, last = int(parts[0]), int(parts[-1])
        if not 1 <= first <= last or last - first + 1 > MAX_RANGE:
            return None
        result.extend(str(n) for n in range(first, last + 1))
        if len(result) > MAX_RANGE:
            return None
    return result


def _scan(text):
    if not isinstance(text, str):
        raise TypeError("需要文本字符串。")
    idx = defaultdict(lambda: defaultdict(list))
    in_refs = False
    tex = bool(re.search(r"\\(?:documentclass|begin|section|bibitem|[a-z]*cite|addbibresource)\b", text))
    body = []
    expanded = 0
    for line, raw in enumerate(text.lstrip("\ufeff").splitlines(), 1):
        s = re.sub(r"(?<!\\)%.*", "", raw).strip() if tex else raw.strip()
        for m in PLACEHOLDER.finditer(s):
            idx["placeholder"][m[0][:48]].append(line)
        for m in DOI.finditer(s):
            token = m[0].lower().rstrip(".,;:]}）")
            while token.endswith(")") and token.count(")") > token.count("("):
                token = token[:-1]
            idx["doi"][token].append(line)
        s = DOI.sub(" ", s)
        if TEX_SOURCE.search(s):
            idx["external"]["bibliography"].append(line)
        for m in BIBITEM.finditer(s):
            idx["tex_ref"][m[1].strip()].append(line)
        heading = re.sub(r"^\\(?:section|chapter)\*?\{(.*)\}$", r"\1", s).strip("* ")
        if REFS.fullmatch(heading) or s.startswith(r"\begin{thebibliography}"):
            in_refs = True
            continue
        if in_refs and (s.startswith(r"\end{thebibliography}") or END.match(heading)):
            in_refs = False
            continue
        if in_refs:
            m = ENTRY.match(s)
            if m:
                idx["num_ref"][str(int(next(p for p in m.groups() if p)))].append(line)
            continue
        if BIBITEM.search(s):
            continue
        for m in TEX_CITE.finditer(s):
            if m[0].startswith(r"\nocite"):
                continue
            for key in m[1].split(","):
                if key.strip() and key.strip() != "*":
                    idx["tex_cite"][key.strip()].append(line)
        s = TEX_CITE.sub(" ", s)
        if tex:
            s = re.sub(r"\\(?:label|ref|eqref|pageref|bibliography|addbibresource)\{[^{}]*\}", " ", s)
            s = re.sub(r"\\[a-zA-Z]+\*?", " ", s).replace(r"\%", "%")
        for m in BRACKETS.finditer(s):
            nums = _numbers(m[1])
            if nums is None or expanded + len(nums) > MAX_REFERENCES:
                idx["skipped"]["range"].append(line)
                continue
            expanded += len(nums)
            for n in nums:
                idx["num_cite"][n].append(line)
        body.append((line, BRACKETS.sub(" ", s)))
    return idx, body


def _check(idx, prefix):
    cites, refs = idx[prefix + "_cite"], idx[prefix + "_ref"]
    external = prefix == "tex" and bool(idx["external"])
    skipped = prefix == "num" and bool(idx["skipped"])
    if external:
        status = "external"
    elif skipped:
        status = "partial"
    elif cites and refs:
        status = "checked"
    elif cites or refs:
        status = "unverified"
    else:
        status = "not_detected"
    # Incomplete evidence cannot establish a missing entry or an unused reference.
    missing = cites.keys() - refs.keys() if refs and not external else set()
    unused = refs.keys() - cites.keys() if cites and not (external or skipped) else set()
    duplicates = [key for key, lines in refs.items() if len(lines) > 1]
    return {"status": status, "cited_count": len(cites), "entry_count": sum(map(len, refs.values())),
            "cited": _items(cites, cites), "missing": _items(cites, missing),
            "uncited": _items(refs, unused), "duplicate": _items(refs, duplicates)}


LIMIT = "各列表最多显示 25 项，每项最多列出 10 个行号，按输入文本从第 1 行计。"
BOUNDARY = ("仅检查可识别的文本格式，不验证文献真伪或论断。数字方括号也可能表示数据。"
            "作者年份制、脚注、跨行命令、复杂排版和外部文献库须另查。"
            "未识别到文献表或引文时，不据此推断缺失或未引用。")


def audit(text: str) -> dict:
    idx, body = _scan(text)
    duplicates = [key for key, lines in idx["doi"].items() if len(lines) > 1]
    return {
        "status": "ok",
        "words": {"count": sum(len(WORD.findall(s)) for _, s in body),
                  "method": "按英文连续字母计，内部连字符和撇号相连计一个词。含标题及图注，排除识别到的文献表、DOI 与引文。仅估算，需核对期刊口径。"},
        "placeholders": _items(idx["placeholder"], idx["placeholder"]),
        "numeric": _check(idx, "num"), "tex": _check(idx, "tex"),
        "duplicate_dois": _items(idx["doi"], duplicates),
        "skipped_ranges": _items(idx["skipped"], idx["skipped"]),
        "external_bibliography": _items(idx["external"], idx["external"]),
        "limits": [LIMIT, BOUNDARY, "单组最多展开 100 个编号，全文最多 10000 个。重复 DOI 也可能来自正文与文末的正常复现。"],
    }


def _signals(text):
    idx, body = _scan(text)
    found = {key: defaultdict(list) for key in ("quantities", "direction", "qualifiers", "citations")}
    for key, label in (("num_cite", "number"), ("tex_cite", "tex")):
        for token, lines in idx[key].items():
            found["citations"][label + " " + token] = lines
    for line, s in body:
        for match in QUANTITY.finditer(s):
            # Keep the distinction between m s (metre seconds) and ms (milliseconds).
            token = match[0].replace("−", "-").replace("µ", "μ")
            token = re.sub(r"(?<=[A-Za-z])\s+(?=[a-zA-Zμ])", "·", token)
            token = re.sub(r"\s+", "", token)
            found["quantities"][token].append(line)
        for key, pattern in (("direction", DIRECTION), ("qualifiers", QUALIFIER)):
            for match in pattern.finditer(s):
                found[key][match[0].lower()].append(line)
    return found, _items(idx["skipped"], idx["skipped"])


def compare(before: str, after: str) -> dict:
    old, old_skipped = _signals(before)
    new, new_skipped = _signals(after)
    changes = {}
    for name in old:
        a, b = old[name], new[name]
        def delta(x, y):
            return _items(x, (k for k in x if len(x[k]) > len(y.get(k, ()))), y)
        changes[name] = {"removed": delta(a, b), "added": delta(b, a)}
    return {"status": "ok", "changes": changes,
            "skipped_ranges": {"before": old_skipped, "after": new_skipped},
            "limits": [LIMIT, "按正文词项出现次数比较，removed 与 added 分别列原稿与改稿位置，difference 为次数差。"
                       "提示需复核的变化，不能自动判错。词项重排、数值对调、未识别单位、公式和隐含语义仍需人工核对。"]}


def main():
    parser = argparse.ArgumentParser(description="只读检查 UTF-8 论文文本，不联网或改动原文件。")
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("audit", help="检查单篇文本").add_argument("path", type=Path)
    both = sub.add_parser("compare", help="比较改稿前后")
    both.add_argument("before", type=Path)
    both.add_argument("after", type=Path)
    args = parser.parse_args()
    try:
        result = (audit(args.path.read_text(encoding="utf-8-sig")) if args.action == "audit"
                  else compare(args.before.read_text(encoding="utf-8-sig"),
                               args.after.read_text(encoding="utf-8-sig")))
    except (OSError, UnicodeError) as error:
        parser.error(str(error))
    if hasattr(sys.stdout, "reconfigure") and not sys.stdout.isatty():
        sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
