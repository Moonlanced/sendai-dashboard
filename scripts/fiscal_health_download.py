"""Download 総務省「地方公共団体の主要財政指標一覧」, every fiscal year since FY2003.

  data/raw/fiscal_health/<FY>/designated_cities.xls[x]   政令指定都市の主要財政指標
  data/raw/fiscal_health/<FY>/all_municipalities.xls[x]  全市町村の主要財政指標 (for the Miyagi comparison)

Each year has its own page, linked from https://www.soumu.go.jp/iken/shihyo_ichiran.html; the
files are found by their link text, not their address (the address scheme changed in FY2023).

Usage:
    python scripts/fiscal_health_download.py
Already-downloaded files are skipped. Fails loudly (non-zero exit) if a year from FY2008 on is
missing either file, a file isn't Excel, or the index lists no years. Before FY2008 a missing
file is only noted.
"""
from __future__ import annotations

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

OUT = Path(__file__).resolve().parent.parent / "data" / "raw" / "fiscal_health"
INDEX = "https://www.soumu.go.jp/iken/shihyo_ichiran.html"
UA = {"User-Agent": "sendai-dashboard/0.7 (portfolio project; contact via GitHub)"}
PAUSE = 0.8
MAGIC = {".xlsx": b"PK", ".xls": b"\xd0\xcf\x11\xe0"}
ERA = {"平成": 1988, "令和": 2018}
FILES = {"designated_cities": "政令指定都市の主要財政指標", "all_municipalities": "全市町村の主要財政指標"}


def get(url: str) -> bytes:
    with urlopen(Request(url, headers=UA), timeout=60, context=SSL_CONTEXT) as resp:
        return resp.read()


def decode(raw: bytes) -> str:
    """総務省 pages are Shift_JIS, some newer ones UTF-8: use the declared charset, else try both strictly."""
    m = re.search(rb'charset=["\']?([A-Za-z0-9_-]+)', raw[:4000])
    tries = [m.group(1).decode().lower()] if m else []
    tries += ["utf-8", "cp932"]
    for enc in tries:
        enc = {"shift_jis": "cp932", "sjis": "cp932", "x-sjis": "cp932", "shift-jis": "cp932"}.get(enc, enc)
        try:
            return raw.decode(enc)
        except (UnicodeDecodeError, LookupError):
            continue
    raise ValueError("page is neither UTF-8 nor Shift_JIS")


def anchors(url: str) -> list[tuple[str, str]]:
    """[(absolute href, label)] where label = the link's own text and image alt text, plus the text
    just before the link inside the same list item or paragraph (older pages put the file name
    beside an "EXCEL" icon instead of inside the link)."""
    page = decode(get(url))
    out = []
    for m in re.finditer(r'<a\s[^>]*href="([^"]+)"[^>]*>(.*?)</a>', page, flags=re.S | re.I):
        h, t = m.group(1), m.group(2)
        before = re.split(r"<(?:li|p|tr|td|br)\b[^>]*>", page[max(0, m.start() - 400):m.start()], flags=re.I)[-1]
        alt = " ".join(re.findall(r'alt="([^"]*)"', t))
        text = re.sub(r"<[^>]+>|\s+", "", html.unescape(before + t)) + alt
        out.append((urljoin(url, h), text))
    return out


def main() -> int:
    failed = []
    try:
        years = []
        for u, t in anchors(INDEX):
            if m := re.search(r"(平成|令和)(\d+|元)年度主要財政指標一覧", t):
                years.append((ERA[m.group(1)] + (1 if m.group(2) == "元" else int(m.group(2))), u))
    except Exception as exc:
        print(f"FAIL  {INDEX}: {exc}", file=sys.stderr)
        return 1
    if not years:
        links = anchors(INDEX)
        print(f"FAIL  {INDEX}: no year pages listed (layout changed?). {len(links)} links on the page; "
              f"the first ones containing 年度: {[t for _, t in links if '年度' in t][:5]}", file=sys.stderr)
        return 1
    print(f"{len(years)} fiscal years listed: FY{min(y for y, _ in years)}–FY{max(y for y, _ in years)}")
    for fy, page in sorted(years):
        time.sleep(PAUSE)
        try:
            links = anchors(page)
        except Exception as exc:
            print(f"FAIL  FY{fy} page {page}: {exc}", file=sys.stderr)
            failed.append(page)
            continue
        for name, text in FILES.items():
            url = next((u for u, t in links if text in t and u.lower().endswith((".xls", ".xlsx"))), None)
            if url is None:
                if fy < 2008:  # before the 2007 fiscal-soundness law some years only have PDFs
                    print(f"note  FY{fy}: no '{text}' Excel link (older year, skipped)")
                else:
                    print(f"FAIL  FY{fy}: no '{text}' Excel link on {page}", file=sys.stderr)
                    failed.append(f"FY{fy} {name}")
                continue
            ext = Path(url).suffix.lower()
            target = OUT / str(fy) / f"{name}{ext}"
            if target.exists() and target.stat().st_size > 0:
                print(f"skip  FY{fy} {name}")
                continue
            time.sleep(PAUSE)
            try:
                data = get(url)
                if not data.startswith(MAGIC[ext]):
                    raise ValueError(f"not a {ext} file")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
                (target.parent / "SOURCE.txt").open("a", encoding="utf-8").write(f"{name}: {url}\n")
                print(f"ok    FY{fy} {name}{ext}  {len(data) / 1024:.0f} KB")
            except Exception as exc:
                print(f"FAIL  FY{fy} {url}: {exc}", file=sys.stderr)
                failed.append(url)
    if failed:
        print(f"\n{len(failed)} failure(s):\n  " + "\n  ".join(failed), file=sys.stderr)
        return 1
    print("\nall fiscal-health downloads ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
