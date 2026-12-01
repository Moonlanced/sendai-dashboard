"""Download chapters of the 仙台市統計書 (city yearbook), newest 15 editions, for one theme.

  python scripts/yearbook_download.py economy   → data/raw/economy/<edition>/<chapter>/
      事業所, 工業, 商業, 市民経済計算, 労働
  python scripts/yearbook_download.py finance   → data/raw/finance/<edition>/<chapter>/
      財政 (settlements, revenue and expenditure, city bonds, city taxes)
  python scripts/yearbook_download.py children  → data/raw/children/<edition>/<chapter>/
      社会福祉 (nurseries, child allowances, care, public assistance), 教育・文化 (schools, pupils, libraries)

Two page layouts exist:
  2022 editions on: the edition page links one Excel file per chapter (documents/r7_19.xls, 19.xls, ...)
  2021 and older:   the edition has a chapter page (r03-01/20.html) with one Excel file per table
Chapters are found by their title, not their number (numbers changed between editions). A link
only counts if it belongs to the edition being read (every page has sidebar links to other editions).

Already-downloaded files are skipped. Fails loudly (non-zero exit) if the newest edition is
missing a chapter, a file isn't Excel, or two editions return identical files.
Prints a table of which editions had which chapters, so gaps are visible.
"""
from __future__ import annotations

import hashlib
import html
import re
import ssl
import sys
import time
from pathlib import Path
from urllib.parse import urljoin
from urllib.request import Request, urlopen

try:  # verify HTTPS against the OS trust store, like a browser (see download.py)
    import truststore

    SSL_CONTEXT = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
except ImportError:
    SSL_CONTEXT = ssl.create_default_context()

RAW = Path(__file__).resolve().parent.parent / "data" / "raw"
UA = {"User-Agent": "sendai-dashboard/0.6 (portfolio project; contact via GitHub)"}
PAUSE = 0.5
MAGIC = {".xlsx": b"PK", ".xls": b"\xd0\xcf\x11\xe0"}
INDEX = "https://www.city.sendai.jp/chosatoke/shise/toke/tokesho/index.html"
EDITIONS = 15
# theme -> {folder name: every word the chapter link text must contain}
THEMES = {
    "economy": {"事業所": ["事業所"], "工業": ["工業"], "商業": ["商業"], "市民経済計算": ["経済計算"], "労働": ["労働"]},
    "finance": {"財政": ["財政"]},
    "children": {"社会福祉": ["社会福祉"], "教育・文化": ["教育"]},
}


def get(url: str) -> bytes:
    with urlopen(Request(url, headers=UA), timeout=60, context=SSL_CONTEXT) as resp:
        return resp.read()


def anchors(url: str) -> list[tuple[str, str]]:
    """[(absolute href, visible text)] for every link on a page."""
    page = get(url).decode("utf-8", errors="replace")
    return [(urljoin(url, h), re.sub(r"<[^>]+>|\s+", "", html.unescape(t)))
            for h, t in re.findall(r'<a\s[^>]*href="([^"]+)"[^>]*>(.*?)</a>', page, flags=re.S | re.I)]


def fetch(url: str, folder: Path) -> str | None:
    target = folder / url.rsplit("/", 1)[1]
    if target.exists() and target.stat().st_size > 0:
        return None
    try:
        data = get(url)
        if not data.startswith(MAGIC.get(target.suffix.lower(), b"?")):
            raise ValueError(f"not a {target.suffix} file")
        target.write_bytes(data)
        print(f"ok    {folder.parent.name}/{folder.name}/{target.name}  {len(data) / 1024:.0f} KB")
        return None
    except Exception as exc:
        print(f"FAIL  {url}: {exc}", file=sys.stderr)
        return url
    finally:
        time.sleep(PAUSE)


def chapter_files(edition_url: str, links_here: list[tuple[str, str]], slug: str, words: list[str]) -> list[str]:
    def wanted(text: str) -> bool:
        return all(w in text for w in words) and not (words == ["事業所"] and "電気" in text)

    # layout 1: one Excel file per chapter, linked from the edition page with the chapter title
    # (named r7_11.xls, 11.xls, h23tokeisho_11.xls, ... depending on the year). Sidebar links to
    # other editions point to HTML pages, and anything inside another edition's folder is skipped.
    def own(u: str) -> bool:
        m = re.search(r"/([rhs]\d\d-01)/", u)
        return m is None or m.group(1) == slug

    files = [u for u, t in links_here if wanted(t) and u.lower().endswith((".xls", ".xlsx")) and own(u)]
    if files:
        return files
    # layout 2: a chapter page inside this edition's own folder
    chapter = next((u for u, t in links_here if f"/{slug}/" in u and wanted(t) and not u.lower().endswith((".xls", ".xlsx", ".pdf"))), None)
    if chapter is None:
        return []
    time.sleep(PAUSE)
    return [u for u, _ in anchors(chapter) if u.lower().endswith((".xls", ".xlsx")) and f"/{slug}/" in u]


def main(theme: str) -> int:
    if theme not in THEMES:
        print(f"unknown theme {theme!r}; choose one of {', '.join(THEMES)}", file=sys.stderr)
        return 2
    CHAPTERS, OUT = THEMES[theme], RAW / theme
    failed: list[str] = []
    try:
        editions = [(u, t) for u, t in anchors(INDEX) if re.search(r"(令和|平成)\S*年版", t)][:EDITIONS]
    except Exception as exc:
        print(f"FAIL  page {INDEX}: {exc}", file=sys.stderr)
        return 1
    if not editions:
        print(f"FAIL  {INDEX}: no edition links (layout changed?)", file=sys.stderr)
        return 1
    seen: dict[str, str] = {}
    grid: dict[str, dict[str, int]] = {}
    for k, (edition_url, label) in enumerate(editions):
        m = re.search(r"/([rhs])(\d\d)-01", edition_url)
        if not m:
            print(f"FAIL  {label}: cannot read edition code from {edition_url}", file=sys.stderr)
            failed.append(edition_url)
            continue
        slug = f"{m.group(1)}{m.group(2)}-01"
        time.sleep(PAUSE)
        try:
            links_here = anchors(edition_url)
        except Exception as exc:
            print(f"FAIL  {label}: {exc}", file=sys.stderr)
            failed.append(edition_url)
            continue
        grid[label] = {}
        for chapter, words in CHAPTERS.items():
            try:
                files = list(dict.fromkeys(chapter_files(edition_url, links_here, slug, words)))
            except Exception as exc:
                files, err = [], exc
            else:
                err = None
            grid[label][chapter] = len(files)
            if not files:
                msg = f"{label} {chapter}: no Excel files found" + (f" ({err})" if err else "")
                if k == 0:  # the newest edition must have every chapter
                    print(f"FAIL  {msg}", file=sys.stderr)
                    failed.append(f"{edition_url} {chapter}")
                else:
                    print(f"note  {msg}")
                continue
            folder = OUT / re.sub(r"\W", "", label) / chapter
            folder.mkdir(parents=True, exist_ok=True)
            failed += [f for u in files if (f := fetch(u, folder))]
            digest = hashlib.sha256(b"".join(p.read_bytes() for p in sorted(folder.iterdir()))).hexdigest()
            if digest in seen:
                print(f"FAIL  {label} {chapter}: identical to {seen[digest]} — wrong links followed", file=sys.stderr)
                failed.append(f"{edition_url} {chapter}")
            seen[digest] = f"{label} {chapter}"

    print("\nfiles per edition and chapter:")
    print("  " + "edition".ljust(12) + "".join(c.ljust(10) for c in CHAPTERS))
    for label, row in grid.items():
        print("  " + label.ljust(12) + "".join(str(row.get(c, "-")).ljust(12) for c in CHAPTERS))
    if failed:
        print(f"\n{len(failed)} failure(s):\n  " + "\n  ".join(failed), file=sys.stderr)
        return 1
    print(f"\nall {theme} downloads ok")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else ""))
