"""Refresh the single-file browser edition from the Markdown sources."""
import argparse
import json
from wording import ROOT, RELATED, load_rows

PAGE = ROOT / "assets" / "wording.html"


def rendered():
    source = PAGE.read_text(encoding="utf-8")
    opening = '<script id="data" type="application/json">'
    start = source.index(opening) + len(opening)
    end = source.index("</script>", start)
    payload = {"rows": list(load_rows()), "related": RELATED}
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    return source[:start] + data + source[end:]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="从内置词表和句型刷新离线页的数据。")
    parser.add_argument("--check", action="store_true", help="只验证数据一致性")
    args = parser.parse_args()
    output = rendered()
    if args.check:
        if PAGE.read_text(encoding="utf-8") != output:
            parser.error("离线页数据与 Markdown 表格不一致。请运行 python -B scripts/build_wording.py")
        print("OK")
    else:
        PAGE.write_bytes(output.encode("utf-8"))
