"""Read the two local teaching lists by column. No network, index or PDF copies."""
import argparse
from bisect import bisect
from collections import Counter
from hashlib import sha256
from pathlib import Path
import re

try:
    import pypdfium2 as pdf
except ImportError:
    raise SystemExit("当前 Python 缺少 pypdfium2。请按 references/handbooks.md 安装可选依赖，或直接查原表。")

# Layout-dependent extraction must not silently run against a different edition.
EDITIONS = {
    2: "f6e47ceff34ddbb11de510d1673cbcad2a5ac49c47962dc9b7be74e519188f6b",
    3: "60e2d60ed8c70f9a573095b3126a0e2abb69b1ea11483d6e90c62b43f2d0c451",
}


def pages(folder, number):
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


def main():
    parser = argparse.ArgumentParser(description="在本地 02 搭配表和 03 词族表中查英文实词。")
    parser.add_argument("query", nargs="+")
    parser.add_argument("--pdf-dir", type=Path, required=True, help="存放 02 和 03 两份词表的目录")
    parser.add_argument("--limit", type=int, default=10)
    args = parser.parse_args()
    keys = terms(" ".join(args.query))
    if not keys or args.limit < 1:
        parser.error("请输入英文实词，并使用正数作为显示上限。")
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


if __name__ == "__main__":
    main()
