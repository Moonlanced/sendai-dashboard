"""Fiscal-health indicators (主要財政指標) for Sendai, the designated cities and Miyagi's municipalities.

Input:  data/raw/fiscal_health/<FY>/designated_cities.xls[x], all_municipalities.xls[x]
        (python scripts/fiscal_health_download.py), 総務省「地方公共団体の主要財政指標一覧」
Columns are found by their header text (their order changed in FY2006).

Output: data/processed/fiscal_health/
  indicators.csv   fiscal_year, group (designated / miyagi / average), pref, city, indicator, value, no_burden
  checks.csv       every check and its result

Indicators (as named in the files):
  財政力指数       fiscal capability index: standard revenue ÷ standard need, 3-year average. Above 1 = no allocation tax
  経常収支比率     % of recurring general revenue already used by recurring costs (staff, welfare, debt service)
  実質公債費比率   real debt-service ratio, 3-year average (from FY2005; early-warning level 25%)
  将来負担比率     future burden ratio (from FY2007; early-warning level 400% for designated cities, 350% for other
                   municipalities). '-' = no net burden
  ラスパイレス指数 staff pay vs national civil servants = 100
  起債制限比率     the older debt-limit ratio (FY2005–2006 only)

Hard checks (non-zero exit):
  * every year has the designated-city file and every city row reads (numbers or '-')
  * Sendai's values are identical in the designated-city and all-municipality files
  * the printed designated-city average of 財政力指数 (a simple average, per the files' note)
    equals the average of the cities (±0.01)
  * the number of designated cities matches the year (14 in FY2005 → 20 from FY2012)
"""
from __future__ import annotations

import csv
import re
import sys
import unicodedata
from pathlib import Path

import openpyxl
import pandas as pd
import xlrd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "fiscal_health"
OUT = ROOT / "data" / "processed" / "fiscal_health"
INDICATORS = ["財政力指数", "経常収支比率", "実質公債費比率", "将来負担比率", "ラスパイレス指数", "起債制限比率"]
# designated cities by the fiscal year they were designated in (April 1 unless noted)
DESIGNATED_FROM = {"静岡市": 2005, "堺市": 2006, "新潟市": 2007, "浜松市": 2007, "岡山市": 2009, "相模原市": 2010, "熊本市": 2012}
BASE = ["札幌市", "仙台市", "さいたま市", "千葉市", "横浜市", "川崎市", "名古屋市", "京都市", "大阪市", "神戸市", "広島市", "北九州市", "福岡市"]


class CheckError(Exception):
    pass


def norm(v) -> str:
    if v is None:
        return ""
    if isinstance(v, float):
        return str(v)
    # ヶ and ケ are both used in place names (七ヶ浜町 / 七ケ浜町) depending on the year
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", str(v))).replace("ヶ", "ケ")


def rows_of(path: Path) -> list[list]:
    if path.suffix.lower() == ".xls":
        s = xlrd.open_workbook(str(path)).sheet_by_index(0)
        return [[s.cell_value(r, c) for c in range(s.ncols)] for r in range(s.nrows)]
    ws = openpyxl.load_workbook(str(path), read_only=True, data_only=True).worksheets[0]
    return [list(r) for r in ws.iter_rows(values_only=True)]


def value(v):
    """(number or None, no_burden flag). '-' / '－' means none (no net future burden, or not applicable)."""
    if isinstance(v, (int, float)):
        return float(v), False
    s = norm(v)
    if s in ("-", "－", "―", "‐"):
        return None, True
    if s == "":
        return None, False
    try:
        return float(s), False
    except ValueError:
        raise CheckError(f"can't read {v!r}")


def parse(path: Path, pref_only: str | None = None) -> tuple[list[dict], dict[str, dict]]:
    """City rows and the average rows, keyed by indicator name from the header.
    pref_only: read city rows of that prefecture only (Tokyo's wards print some values in brackets)."""
    rows = rows_of(path)
    head = next((i for i, r in enumerate(rows) if "団体名" in [norm(v) for v in r]), None)
    if head is None:
        raise CheckError(f"{path}: no 団体名 header")
    cols = {norm(v): i for i, v in enumerate(rows[head]) if norm(v)}
    found = [k for k in INDICATORS if k in cols]
    if "財政力指数" not in found or "経常収支比率" not in found:
        raise CheckError(f"{path}: indicator columns not found in {list(cols)}")
    cities, averages = [], {}
    for r in rows[head + 1:]:
        c = [norm(v) for v in r]
        if len(c) <= cols["団体名"]:
            continue
        pref, name = c[cols["都道府県名"]], c[cols["団体名"]]
        if not pref or pref.startswith("(注)") or pref.startswith("（注）"):
            continue
        if pref_only and pref != pref_only and "平均" not in pref + name:
            continue
        vals = {}
        for k in found:
            try:
                vals[k] = value(r[cols[k]])
            except CheckError as e:
                raise CheckError(f"{path}: {pref} {name} {k}: {e}")
        if "平均" in pref + name:
            averages[(pref + name).replace("平均", "")] = vals
        elif name.endswith(("市", "町", "村", "区")):
            cities.append({"pref": pref, "city": name, "code": c[cols["団体コード"]] if "団体コード" in cols else "", **vals})
    return cities, averages


def main() -> int:
    years = sorted(int(p.name) for p in RAW.iterdir() if p.is_dir() and p.name.isdigit()) if RAW.exists() else []
    if not years:
        print("FISCAL HEALTH EXTRACTION FAILED: no data — run scripts/fiscal_health_download.py", file=sys.stderr)
        return 1
    out, checks = [], []
    try:
        for fy in years:
            folder = RAW / str(fy)
            dc = next(folder.glob("designated_cities.xls*"), None)
            am = next(folder.glob("all_municipalities.xls*"), None)
            if dc is None or am is None:
                raise CheckError(f"FY{fy}: designated_cities or all_municipalities file missing")
            cities, avgs = parse(dc)
            names = [c["city"] for c in cities]
            expected = set(BASE) | {n for n, y in DESIGNATED_FROM.items() if y <= fy}
            if set(names) != expected:
                raise CheckError(f"FY{fy}: designated cities {sorted(set(names) ^ expected)} differ from the expected list")
            # printed simple average of 財政力指数
            printed = next((v["財政力指数"][0] for k, v in avgs.items() if "政令" in k), None)
            calc = sum(c["財政力指数"][0] for c in cities) / len(cities)
            if printed is None or abs(printed - calc) > 0.011:
                raise CheckError(f"FY{fy}: designated-city average 財政力指数 printed {printed}, calculated {calc:.3f}")
            allc, all_avg = parse(am, "宮城県")
            sendai_d = next(c for c in cities if c["city"] == "仙台市")
            sendai_a = next((c for c in allc if c["pref"] == "宮城県" and c["city"] == "仙台市"), None)
            if sendai_a is None:
                raise CheckError(f"FY{fy}: 仙台市 not in the all-municipality file")
            diff = [k for k in INDICATORS if k in sendai_d and sendai_d[k] != sendai_a.get(k)]
            if diff:
                raise CheckError(f"FY{fy}: Sendai differs between the two files for {diff}")
            miyagi = [c for c in allc if c["pref"] == "宮城県"]
            for grp, rows in [("designated", cities), ("miyagi", miyagi)]:
                for c in rows:
                    for k in INDICATORS:
                        if k in c:
                            v, nb = c[k]
                            out.append({"fiscal_year": fy, "group": grp, "pref": c["pref"], "city": c["city"],
                                        "indicator": k, "value": v, "no_burden": nb})
            for label, vals in list(avgs.items()) + [(k, v) for k, v in all_avg.items() if "全国" in k]:
                for k, (v, nb) in vals.items():
                    if v is not None:
                        out.append({"fiscal_year": fy, "group": "average", "pref": "", "city": label, "indicator": k,
                                    "value": v, "no_burden": False})
            checks.append([f"FY{fy}", "designated cities as expected; printed 財政力指数 average matches; Sendai identical in both files",
                           True, f"{len(cities)} designated cities, {len(miyagi)} Miyagi municipalities; average {printed} vs {calc:.3f}"])
    except (CheckError, StopIteration, KeyError) as e:
        print(f"FISCAL HEALTH EXTRACTION FAILED: {type(e).__name__}: {e}", file=sys.stderr)
        return 1

    missing = sorted(set(range(2003, years[-1] + 1)) - set(years))
    if missing:
        checks.append(["years", "every fiscal year since FY2003", "explained",
                       f"no Excel files for FY{', FY'.join(map(str, missing))} (PDF only on 総務省's pages)"])
    OUT.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(out)
    df.to_csv(OUT / "indicators.csv", index=False)
    with open(OUT / "checks.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["source", "check", "passed", "detail"])
        w.writerows(checks)
    print(f"ok: FY{years[0]}–FY{years[-1]}, {len(df)} values; {sum(1 for c in checks if c[2] is False)} source issue(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
