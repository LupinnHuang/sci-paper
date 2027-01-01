"""Look up public Crossref records. Title and year checks run locally."""
import argparse
import html
from http.client import HTTPException
import json
import re
import sys
import unicodedata
from urllib.error import HTTPError
from urllib.parse import quote, unquote, urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

API = "https://api.crossref.org/works"
UNKNOWN = "未报告"
NOTE = ("仅核对 Crossref 登记的书目信息。检索命中或题名和年份相符，"
        "均不能证明原文支持具体论断。请核对原始论文及更正、撤稿记录。")


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def _read(url):
    request = Request(url, headers={
        "User-Agent": "sci-paper/1.0 (https://github.com/LupinnHuang/sci-paper)",
        "Accept": "application/json",
    })
    with build_opener(_NoRedirect).open(request, timeout=12) as response:
        payload = json.loads(response.read(8 * 1024 * 1024))
    if not isinstance(payload, dict) or payload.get("status") != "ok":
        raise ValueError("Bad response")
    message = payload.get("message")
    if not isinstance(message, dict):
        raise ValueError("Bad record")
    return message


def _failure(status, message):
    return {"status": status, "message": message}


def _fetch(url, *, single):
    try:
        return _read(url), None
    except HTTPError as error:
        error.close()
        if error.code == 404 and single:
            return None, _failure("not_found", "Crossref 未收录此 DOI 或 DOI 有误。也可能由其他机构注册。")
        if error.code == 429:
            return None, _failure("unavailable", "Crossref 请求受限，请稍后重试。核验未完成。")
        return None, _failure("unavailable", f"Crossref 返回 HTTP {error.code}，核验未完成。")
    except (HTTPException, OSError):
        return None, _failure("unavailable", "无法连接 Crossref 或连接超时。核验未完成。")
    except (ValueError, RecursionError):
        return None, _failure("invalid_response", "Crossref 未返回完整、可解析的记录。")


def _doi(value):
    if not isinstance(value, str):
        return ""
    s = re.sub(r"^doi\s*[:：]\s*", "", value.strip(), flags=re.I)
    s = s.strip().lstrip("([（【“‘\"'<")
    if re.match(r"^https?://(?:dx\.)?doi\.org/", s, flags=re.I):
        s = unquote(urlsplit(s).path[1:])
    # Retain balanced parentheses in older publisher DOIs.
    pairs = {")": "(", "]": "[", "}": "{", ">": "<"}
    while s:
        s = s.rstrip(".,;:，。；：、”’）】\"'")
        if not s or s[-1] not in pairs or s.count(s[-1]) <= s.count(pairs[s[-1]]):
            break
        s = s[:-1]
    if (len(s) > 512 or not re.fullmatch(r"10\.[0-9]{4,9}/[^\s\x00-\x1f\x7f]+", s)
            or any(part in {".", ".."} for part in s.split("/"))):
        return ""
    return s.lower()


def _text(value):
    if isinstance(value, list):
        value = value[0] if value else ""
    if not isinstance(value, str):
        return ""
    value = re.sub(r"</?(?:[a-z]+:)?[a-z][\w-]*(?:\s[^<>]*)?/?>", "", value, flags=re.I)
    return " ".join(html.unescape(value).split())


def _years(work):
    years = {}
    for key in ("published", "published-print", "published-online", "issued"):
        try:
            value = work[key]["date-parts"][0][0]
        except (KeyError, TypeError, IndexError):
            continue
        if re.fullmatch(r"[1-9][0-9]{3}", str(value)):
            years[key] = int(value)
    return years


def _record(work):
    authors = []
    contributors = work.get("author")
    for author in contributors if isinstance(contributors, list) else []:
        if not isinstance(author, dict):
            continue
        name = _text(author.get("name")) or " ".join(
            _text(author.get(k)) for k in ("given", "family", "suffix")).strip()
        if name:
            authors.append(name)
    years = _years(work)
    doi = _doi(work.get("DOI"))
    encoded = quote(doi, safe="/")
    kind = _text(work.get("type"))
    container = _text(work.get("container-title"))
    return {
        "title": _text(work.get("title")) or UNKNOWN,
        "authors": authors or [UNKNOWN],
        "year": next(iter(years.values()), UNKNOWN) if len(set(years.values())) <= 1 else "多个年份，见 years",
        "years": years,
        "type": kind or UNKNOWN,
        "journal": container if kind == "journal-article" and container else UNKNOWN,
        "container": container or UNKNOWN,
        "doi": doi or UNKNOWN,
        "url": "https://doi.org/" + encoded if doi else UNKNOWN,
        "source": API + "/" + encoded if doi else UNKNOWN,
    }


def search(query, limit=5):
    """Send only the explicit public query and result count to Crossref."""
    if (not isinstance(query, str) or not query.strip() or len(query) > 300
            or "\n" in query or "\r" in query):
        return _failure("invalid_input", "请输入不超过 300 字符的单行公开检索词。不要输入未发表的稿件。")
    if type(limit) is not int or not 1 <= limit <= 20:
        return _failure("invalid_input", "limit 必须是 1 至 20 的整数。")
    url = API + "?" + urlencode({"query.bibliographic": query.strip(), "rows": limit})
    message, error = _fetch(url, single=False)
    if error:
        return error
    items = message.get("items")
    if not isinstance(items, list) or not all(isinstance(row, dict) for row in items):
        return _failure("invalid_response", "Crossref 检索结果格式异常。")
    results = [_record(item) for item in items[:limit]]
    return {"status": "ok", "results": results, "source": url, "note": NOTE}


def _title_key(value):
    # Retain numbers, symbols, and internal punctuation (including chemical names).
    return unicodedata.normalize("NFC", _text(value)).casefold().rstrip(".。")


def verify(doi, title="", year=""):
    """Retrieve the DOI only. Compare the supplied citation locally."""
    identifier = _doi(doi)
    if not identifier:
        return _failure("invalid_input", "请输入单个 DOI 或 doi.org 链接。")
    if not isinstance(title, str) or not isinstance(year, (int, str)):
        return _failure("invalid_input", "标题须为字符串，年份须为四位数字。")
    year = str(year).strip()
    if year and not re.fullmatch(r"[1-9][0-9]{3}", year):
        return _failure("invalid_input", "年份须为四位数字。")
    work, error = _fetch(API + "/" + quote(identifier, safe="/"), single=True)
    if error:
        return error
    if _doi(work.get("DOI")) != identifier:
        return _failure("invalid_response", "返回的 DOI 缺失或与请求不一致，不能确认该记录。")
    record = _record(work)
    checks = {"title": "not_requested", "year": "not_requested"}
    if title.strip():
        if record["title"] == UNKNOWN:
            checks["title"] = "not_reported"
        else:
            checks["title"] = ("match" if _title_key(title) == _title_key(record["title"])
                               else "mismatch")
    years = set(record["years"].values())
    if year:
        if not years:
            checks["year"] = "not_reported"
        elif int(year) not in years:
            checks["year"] = "mismatch"
        else:
            checks["year"] = "match" if len(years) == 1 else "ambiguous"
    note = NOTE
    if title.strip():
        note += " 题名比对忽略大小写、排版和句末句点，请另核对化学式及其他大小写敏感的符号。"
    if len(years) > 1:
        note += " 同一记录有多个出版年份，请按引用版本核对在线、印刷及其他出版日期。"
    return {"status": "ok", "record": record, "checks": checks, "note": note}


def main():
    parser = argparse.ArgumentParser(description="检索 Crossref 或核对 DOI。仅提交公开的关键词或 DOI。")
    sub = parser.add_subparsers(dest="command", required=True)
    find = sub.add_parser("search", help="检索公开题名、作者或主题")
    find.add_argument("query")
    find.add_argument("--limit", type=int, default=5)
    check = sub.add_parser("verify", help="按 DOI 查登记记录，在本机核对题名和年份")
    check.add_argument("doi")
    check.add_argument("--title", default="")
    check.add_argument("--year", default="")
    args = parser.parse_args()
    result = (search(args.query, args.limit) if args.command == "search"
              else verify(args.doi, args.title, args.year))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
