"""Search the bundled bilingual writing tables. PDF verification is opt-in."""
import argparse
from bisect import bisect
from collections import Counter
from hashlib import sha256
from pathlib import Path
import re
import sys
import unicodedata

ROOT = Path(__file__).resolve().parent.parent
BOOKS = {"A": "academic", "T": "technical", "S": "frames"}
LABELS = {"A": "通用学术词汇", "T": "专业词汇", "S": "论文句型"}
KINDS = {"all": "ATS", "words": "AT", "academic": "A", "technical": "T", "frames": "S"}
# Related search intents, never instructions to substitute words in the manuscript.
RELATED = [
    ["研究空白", "研究缺口", "研究不足", "研究空缺", "知识空白", "知识缺口", "gap"],
    ["roi", "rois", "感兴趣区域", "测量区域", "测试区域"],
    ["si", "补充材料", "supporting information"],
    ["研究局限性", "研究局限", "局限性", "局限", "限制", "适用范围", "limitation", "limitations"],
    ["谨慎表达", "保留语气", "推测", "不确定", "hedging"],
    ["图注", "题注", "图题", "图例", "caption", "captions"],
    ["无显著差异", "没有显著差异", "差异不显著", "未达显著", "不显著", "未检出差异", "零结果"],
    ["因果关系", "因果", "因果推断", "causality"],
    ["引述", "转述", "引用文献", "文献引用"],
    ["审稿人回复", "审稿回复", "回复审稿人", "回应审稿人", "审稿意见", "rebuttal"],
    ["数据泄露", "数据泄漏", "预处理泄漏", "leakage"],
    ["未来研究", "后续研究", "结论与展望", "未来工作"],
    ["创新点", "研究创新点", "研究贡献", "方法贡献", "contribution"],
    ["统计显著性", "显著性差异", "statistical significance", "statistically significant"],
    ["研究背景", "引言", "background", "introduction"],
    ["外部验证", "external validation"],
    ["高光谱", "hyperspectral"],
    ["交叉验证", "交叉检验", "cross validation"],
    ["补充信息", "补充材料", "supplementary information"],
    ["综述", "文献回顾", "文献综述", "literature review"],
]


def load_rows():
    """Yield [ID, section, headword or purpose, ..., phrases or condition]."""
    for prefix, name in BOOKS.items():
        source = ROOT / "references" / (name + ".md")
        section, count = "", 0
        for line_no, line in enumerate(source.read_text(encoding="utf-8-sig").splitlines(), 1):
            if line.startswith("## "):
                section = line[3:].strip()
            if not line.startswith("|"):
                continue
            cells = [s.strip() for s in line.strip().strip("|").split("|")]
            if cells[0] == "编号" or re.fullmatch(r":?-{2,}:?", cells[0]):
                continue
            count += 1
            if (not section or len(cells) != (4 if prefix == "S" else 5)
                    or cells[0] != f"{prefix}{count:03d}" or not all(cells)):
                raise ValueError(f"{source.name} 第 {line_no} 行的编号、标题或栏目异常。")
            yield [cells[0], section, *cells[1:]]
        if count == 0:
            raise ValueError(f"{source.name} 缺少条目。")


def normalize(value):
    value = unicodedata.normalize("NFKC", value).lower()
    return " ".join(re.findall(r"[a-z0-9α-ω]+|[\u3400-\u9fff]+", value))


def contains(text, query):
    if not query:
        return False
    if re.search(r"[\u3400-\u9fff]", query):
        return query in text
    return f" {query} " in f" {text} "


def rank(row, query):
    """Prefer exact IDs, lemmas and collocations over body or section matches."""
    code, section, *content = row
    exact = content[:1] if code[0] == "S" else [content[0], *content[2].split(",")]
    if query == code.lower():
        return 100
    if any(query == normalize(x) for x in exact):
        return 90
    if code[0] != "S" and any(query == normalize(x) for x in content[-1].split(",")):
        return 85
    title = normalize(content[0] if code[0] == "S" else content[1])
    body, heading = normalize(" ".join(content)), normalize(section)
    if contains(title, query):
        return 80
    if contains(body, query):
        return 70
    if all(contains(body, part) for part in query.split()):
        return 60
    if all(contains(heading + " " + body, part) for part in query.split()):
        return 50
    for group in RELATED:
        if query in group:
            if any(contains(heading, x) for x in group):
                return 40
            if any(contains(body, x) for x in group):
                return 30
    return 0


def lookup(rows, query, kind="all", section=""):
    q, scope = normalize(query), normalize(section)
    if not q and not scope:
        raise ValueError("请提供中英文关键词、条目编号或 --section 栏目。")
    results = []
    for row in rows:
        if row[0][0] not in KINDS[kind] or (scope and not contains(normalize(row[1]), scope)):
            continue
        score = rank(row, q) if q else 1
        if score:
            results.append((score, row))
    return [row for score, row in sorted(results, key=lambda hit: -hit[0])]


def show_results(matches, limit):
    if not matches:
        print("内置库未命中。可试核心名词、较短的中文关键词或 --sections。未收录不代表用法错误。")
        return
    for is_frame, label in ((False, "内置词汇与搭配"), (True, "内置句型")):
        group = [r for r in matches if r[0].startswith("S") == is_frame]
        if not group:
            continue
        print(f"{label} · 匹配 {len(group)} 条，显示 {min(limit, len(group))} 条")
        for code, section, head, *parts in group[:limit]:
            print(f"[{code}] {section} · {head}")
            if is_frame:
                print(f"  {parts[0]}\n  使用条件  {parts[1]}")
            else:
                print(f"  {parts[0]}  /  {parts[1]}\n  搭配  {parts[2]}")


# Layout-dependent extraction must not silently run against a different edition.
EDITIONS = {
    2: "f6e47ceff34ddbb11de510d1673cbcad2a5ac49c47962dc9b7be74e519188f6b",
    3: "60e2d60ed8c70f9a573095b3126a0e2abb69b1ea11483d6e90c62b43f2d0c451",
}


def pages(folder, number):
    import pypdfium2 as pdf
    candidates = list(folder.glob(f"{number:02d} *.pdf"))
    if len(candidates) != 1:
        raise ValueError(f"请核对 {folder} 中的 {number:02d} 号文件，应有一份。")
    data = candidates[0].read_bytes()
    if sha256(data).hexdigest() != EDITIONS[number]:
        raise ValueError(f"{number:02d} 号 PDF 已变化，请核对版本与版式后再查表。")
    with pdf.PdfDocument(data) as doc:
        for i in range(len(doc)):
            page = doc[i]
            text = page.get_textpage()
            try:
                raw = text.get_text_range()
                if len(raw) != text.count_chars():
                    raise ValueError(f"第 {i + 1} 页字符位置不可靠，请查看原页。")
                yield i + 1, text, raw
            finally:
                text.close()
                page.close()


def collocations(folder):
    rows = []
    # The table has seven columns, including two POS columns and optional additions.
    for page, text, raw in pages(folder, 2):
        row = None
        last_right = 0
        for token in re.finditer(r"\S+", raw):
            x = text.get_charbox(token.start(), loose=True)[0]
            col = bisect((71, 120, 225, 270, 382, 435), x)
            if col == 0 and token[0].isdigit() and (row is None or any(row[1:])):
                row = [""] * 7
                rows.append((page, row))
            if row is None:
                continue
            # Artificial line breaks can split a single printed word or row number.
            if row[col] and x - last_right > 1:
                row[col] += " "
            row[col] += token[0]
            last_right = text.get_charbox(token.end() - 1, loose=True)[2]
    pos = {"adj", "n", "adv", "v", "vpp"}
    if len(rows) != 2469 or any(r[0] != str(i) or r[3] not in pos or r[5] not in pos
                               or not r[2] or not r[4] for i, (_, r) in enumerate(rows, 1)):
        raise ValueError("搭配表的编号或栏位与原表不符，请核对原页。")
    return rows


def families(folder):
    groups = []
    sublist = 0
    for page, text, raw in pages(folder, 3):
        for line in re.finditer(r"[^\r\n]+", raw):
            word = line[0].strip().replace("\xad", "")
            if word.startswith("Sublist "):
                sublist = int(word.split()[1])
                continue
            if not sublist or not word:
                continue
            x = text.get_charbox(line.start() + len(line[0]) - len(line[0].lstrip()), loose=True)[0]
            # Page 16 wraps the final 's' of acknowledgements. Page 5 splits re-evaluate.
            if word.startswith("-") or (page == 16 and word == "s"):
                groups[-1][1][-1] += word
                continue
            if min(abs(x - left) for left in (80, 243, 406)) < 12:
                groups.append((sublist, [], set()))
            groups[-1][1].append(word)
            groups[-1][2].add(page)
    counts = Counter(group for group, _, _ in groups)
    if [counts[i] for i in range(1, 11)] != [60] * 9 + [30]:
        raise ValueError("学术词表分组异常，请核对缩进和原页。")
    return groups


def terms(value):
    return set(re.findall(r"[a-z]+(?:-[a-z]+)*", value.lower()))


def pdf_lookup(parser, args):
    try:
        import pypdfium2 as pdf
    except ImportError:
        parser.error("仅查原表需要 pypdfium2。去掉 --pdf-dir 即可查内置库。")
    keys = terms(" ".join(args.query))
    if not keys:
        parser.error("核对原表需要英文检索词。")
    try:
        rows = collocations(args.pdf_dir)
        groups = families(args.pdf_dir)
    except (ValueError, OSError, pdf.PdfiumError) as error:
        parser.error(str(error))
    hits = [(p, r) for p, r in rows if keys <= terms(" ".join(r[k] for k in (1, 2, 4, 6)))]
    print(f"02 搭配表 · {len(hits)} 个编号，按原表分栏，括号项依语境处理")
    for p, r in hits[:args.limit]:
        phrase = [r[1], f"{r[2]} [{r[3]}]", f"{r[4]} [{r[5]}]", r[6]]
        print(f"PDF p.{p} #{r[0]}  " + " | ".join(filter(None, phrase)))
    if not hits:
        print("02 搭配表中未找到包含全部检索词的条目。可改查核心名词或核对专业文献。")
    matches = [(s, words, pp) for s, words, pp in groups if keys.intersection(w.lower() for w in words)]
    print(f"03 词族表 · {len(matches)} 个相关词族，词形依词义和句法选用")
    for s, words, pp in matches[:args.limit]:
        print(f"PDF p.{','.join(map(str, sorted(pp)))} 组{s}  " + ", ".join(dict.fromkeys(words)))


def main():
    if hasattr(sys.stdout, "reconfigure") and not sys.stdout.isatty():
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="离线查学术词汇、搭配和句型。默认读取随附的 Markdown 表格。")
    parser.add_argument("query", nargs="*", help="中文意图、英文词形、搭配或编号")
    parser.add_argument("--kind", choices=KINDS, default="all", help="筛选内置资源类型")
    parser.add_argument("--limit", type=int, default=5, help="词汇和句型各自的显示上限")
    parser.add_argument("--section", default="", help="限定栏目，可单独使用")
    parser.add_argument("--sections", action="store_true", help="列出可筛选的栏目")
    parser.add_argument("--pdf-dir", type=Path, help="仅核对原表时指定 02、03 两份 PDF 的目录")
    args = parser.parse_args()
    if args.limit < 1:
        parser.error("--limit 需要正整数。")
    if args.pdf_dir is not None:
        if args.kind != "all" or args.section or args.sections:
            parser.error("--pdf-dir 仅用于原表核对，不能与内置筛选项合用。")
        return pdf_lookup(parser, args)
    try:
        rows = list(load_rows())
        if args.sections:
            for prefix in KINDS[args.kind]:
                counts = Counter(r[1] for r in rows if r[0][0] == prefix)
                for section, n in counts.items():
                    print(f"{LABELS[prefix]} · {section} ({n})")
            return
        show_results(lookup(rows, " ".join(args.query), args.kind, args.section), args.limit)
    except (ValueError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
