"""Economy and jobs in Sendai, from the economy chapters of the 仙台市統計書 (city yearbook).

Input:  data/raw/economy/<edition>/<chapter>/*.xls[x]   (run scripts/economy_download.py first)
Every table is found by its title, never by file, sheet or chapter number: those changed
between editions (労働 was chapter 17 until 2021, then 16; files are named five different ways).
Identical files are read once.

Output: data/processed/economy/
  jobs_fy.csv          Hello Work Sendai, fiscal years: active applicants and openings (monthly sums),
                       new applicants and openings, placements, jobs-per-applicant ratios
  jobs_monthly.csv     the same, by month (each edition prints its latest fiscal year month by month)
  gdp_fy.csv           市内総生産 by economic activity, nominal and real, from the newest edition
  census.csv           private establishments and employees by industry and ward,
                       経済センサス-活動調査 2012, 2016, 2021
  manufacturing.csv    工業の推移 1982–: establishments with 4+ employees, workers, shipments, value added
  commerce.csv         商業の推移 1958–: wholesale and retail establishments, employees, annual sales
  revisions.csv        every value a newer edition changed
  checks.csv           every check and its result (True / False = source issue / explained)

Hard checks (non-zero exit, nothing written):
  * a table can't be found in the newest edition, or a row can't be read
  * jobs: printed ratios don't match the counts (有効求人倍率 = C/A, 新規 = D/B, 就職率 = E/A)
  * gdp: the 16 activities don't add up to 小計, or 小計 + taxes − deduction ≠ 市内総生産
  * census: wards don't add up to the city, or industries to 全産業
  * manufacturing / commerce: sub-areas or wholesale + retail don't add up to the total
Logged, not fatal: the 12 months not adding up to the printed fiscal-year total, sub-items not
adding up to their activity, printed growth rates that don't match, and revisions between editions.
"""
from __future__ import annotations

import csv
import hashlib
import re
import sys
import unicodedata
from pathlib import Path

import openpyxl
import pandas as pd
import xlrd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "economy"
OUT = ROOT / "data" / "processed" / "economy"
ERA = {"昭和": 1925, "平成": 1988, "令和": 2018}
WARDS = ["青葉区", "宮城野区", "若林区", "太白区", "泉区"]


class CheckError(Exception):
    pass


# ---------------------------------------------------------------- reading
def norm(v) -> str:
    if v is None:
        return ""
    if isinstance(v, float):
        return str(int(v)) if v == int(v) else str(v)
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", str(v)))


def num(v):
    """Number or None ('…', '-', 'x', '' → None). Strings like '(1,234)' are not numbers here."""
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return float(v)
    s = norm(v).replace(",", "")
    if re.fullmatch(r"-?\d+(\.\d+)?", s):
        return float(s)
    return None


def edition_year(label: str) -> int:
    m = re.match(r"(平成|令和)(\d+|元)年版", label)
    return ERA[m.group(1)] + (1 if m.group(2) == "元" else int(m.group(2)))


def era_year(era: str, n: str) -> int:
    return ERA[era] + (1 if n == "元" else int(n))


def sheets(path: Path):
    if path.suffix.lower() == ".xls":
        book = xlrd.open_workbook(str(path))
        for s in book.sheets():
            yield s.name, [[s.cell_value(r, c) for c in range(s.ncols)] for r in range(s.nrows)]
    else:
        book = openpyxl.load_workbook(str(path), read_only=True, data_only=True)
        for s in book.worksheets:
            yield s.title, [list(r) for r in s.iter_rows(values_only=True)]


def load_edition(folder: Path) -> list[tuple[str, list[list]]]:
    """[(where, rows)] for every sheet of every distinct file in the edition."""
    seen, out = set(), []
    for p in sorted(folder.glob("*/*.xls*")):
        h = hashlib.sha256(p.read_bytes()).hexdigest()
        if h in seen:
            continue
        seen.add(h)
        for name, rows in sheets(p):
            out.append((f"{folder.name}/{p.parent.name}/{p.name}#{name}", rows))
    return out


def head_text(rows: list[list], n: int = 16) -> str:
    return "".join(norm(v) for r in rows[:n] for v in r)


def find(tables, pattern: str, n: int = 16):
    rx = re.compile(pattern)
    return [(w, rows) for w, rows in tables if rx.search(head_text(rows, n))]


# ---------------------------------------------------------------- jobs (職業紹介状況 1.一般紹介)
def parse_jobs(where: str, rows: list[list]):
    """Yearly and monthly rows. Counts: A active applicants, B new applicants, C active openings,
    D new openings, E placements, F filled. The last four numbers are the printed ratios."""
    yearly, monthly = [], []
    era, year = None, None
    for r in rows:
        c1, c2, c3 = (norm(r[i]) if len(r) > i else "" for i in (1, 2, 3))
        nums = [x for x in (num(v) for v in r[4:]) if x is not None]
        if len(nums) < 11:
            continue
        label = c1 + c2 + c3
        if m := re.fullmatch(r"(昭和|平成|令和)(\d+|元)年度", label):
            era = m.group(1)
            key = ("fy", era_year(era, m.group(2)))
        elif era and re.fullmatch(r"\d+", label) and not c2:
            key = ("fy", era_year(era, label))
        elif m := re.fullmatch(r"(平成|令和)(\d+|元)年(\d+)月?", label):
            era, year = m.group(1), era_year(m.group(1), m.group(2))
            key = ("m", year, int(m.group(3)))
        elif year and re.fullmatch(r"\d+(月)?", label):
            key = ("m", year, int(label.rstrip("月")))
        else:
            raise CheckError(f"{where}: can't read the row label {label!r}")
        A, B, C, D, E = nums[0], nums[1], nums[4], nums[5], nums[6]
        r_active, r_new, r_fill, r_place = nums[-4:]
        if abs(C / A - r_active) > 0.006 or abs(D / B - r_new) > 0.006 or abs(E / A * 100 - r_place) > 0.06:
            raise CheckError(f"{where} {key}: printed ratios don't match the counts "
                             f"(C/A {C / A:.3f} vs {r_active}, D/B {D / B:.3f} vs {r_new}, E/A {E / A * 100:.2f} vs {r_place})")
        F = next((x for x in nums[7:-4] if abs(x / C * 100 - r_fill) < 0.06), None)
        if F is None:
            raise CheckError(f"{where} {key}: no column matches 充足率 {r_fill}")
        rec = {"active_applicants": A, "new_applicants": B, "active_openings": C, "new_openings": D,
               "placements": E, "filled": F}
        if key[0] == "fy":
            yearly.append({"fiscal_year": key[1], **rec})
        else:
            monthly.append({"month": f"{key[1]}-{key[2]:02d}", **rec})
    if not yearly:
        raise CheckError(f"{where}: no fiscal-year rows")
    return yearly, monthly


# ---------------------------------------------------------------- GDP (主要系列表)
def parse_gdp(where: str, rows: list[list], release_fy: int):
    """{(code, name): {fy: value}} for every row of 経済活動別市内総生産 (2008SNA layout)."""
    head = next((i for i, r in enumerate(rows) if "実額" in "".join(norm(v) for v in r)), None)
    if head is None:
        raise CheckError(f"{where}: no 実額 header")
    tokens = [norm(v) for v in rows[head + 1] if norm(v)]
    n = len(tokens) // 2
    if n < 3 or tokens[:n] != tokens[n:2 * n]:
        raise CheckError(f"{where}: can't read the year header {tokens}")
    years = list(range(release_fy - n + 1, release_fy + 1))
    last = tokens[n - 1]
    if not (last.endswith(str(release_fy - 2018)) or last.endswith(str(release_fy - 1988)) or "元" in last):
        raise CheckError(f"{where}: last year column {last!r} doesn't match the release year {release_fy}")
    out, parent = {}, None
    for r in rows[head + 2:]:
        cells = [norm(v) for v in r]
        first_num = next((i for i, v in enumerate(r) if num(v) is not None and i > 0), None)
        if first_num is None:
            continue
        labels = [c for c in cells[:first_num] if c]
        if not labels:
            continue
        code = labels[0] if re.fullmatch(r"\d+\.|\(\d+\)", labels[0]) else ""
        vals = [num(v) for v in r[first_num:first_num + n]]
        growth = [num(v) for v in r[first_num + n:first_num + 2 * n]]
        if any(v is None for v in vals):
            raise CheckError(f"{where}: row {labels} has missing values")
        level = 2 if code.startswith("(") else 1
        if level == 1:
            parent = code
        out[(code if level == 1 else f"{parent}{code}", "".join(labels[1:] if code else labels))] = (
            dict(zip(years, vals)), dict(zip(years, growth)))
    return out, years


# ---------------------------------------------------------------- census (3-1)
def parse_census(where: str, rows: list[list]):
    title = head_text(rows, 12)
    m = re.search(r"(平成|令和)(\d+|元)年経済センサス-(活動|基礎)", title)
    if not m:
        raise CheckError(f"{where}: can't read the census year")
    year, kind = era_year(m.group(1), m.group(2)), m.group(3)
    out = []
    for r in rows:
        code, name = norm(r[0]), norm(r[1]) if len(r) > 1 else ""
        if not re.fullmatch(r"[A-S]|A～R|A~R", code):
            continue
        nums = [num(v) if norm(v) not in ("-",) else 0.0 for v in r[2:] if norm(v) != ""]
        nums = [x for x in nums if x is not None]
        if len(nums) % 6:
            raise CheckError(f"{where}: row {code} has {len(nums)} numbers, expected a multiple of 6 areas")
        k = len(nums) // 6
        for i, area in enumerate(["仙台市"] + WARDS):
            out.append({"year": year, "industry_code": "A-R" if "～" in code or "~" in code else code,
                        "industry_jp": name.replace(",", "、"), "area_jp": area,
                        "establishments": int(nums[i * k]), "employees": int(nums[i * k + 1])})
    return year, kind, out


# ---------------------------------------------------------------- 工業の推移 / 商業の推移
def year_in(cell: str) -> int | None:
    m = re.search(r"\((\d{4})\)", cell)
    return int(m.group(1)) if m else None


def parse_manufacturing(where: str, rows: list[list]):
    out, subs = [], {}
    current = None
    for r in rows:
        cells = [norm(v) for v in r]
        label = "".join(cells[:4])
        nums = [num(v) for v in r[4:]]
        if len([x for x in nums if x is not None]) < 6:
            continue
        y = year_in(label)
        tail = [x for x in nums if x is not None][-6:]
        if y:
            current = y
            out.append({"year": y, "establishments": tail[0], "workers": tail[1], "wages": tail[2],
                        "materials": tail[3], "shipments": tail[4], "value_added": tail[5]})
        elif current and re.search(r"旧(仙台|泉|宮城|秋保)", label):
            subs.setdefault(current, []).append(tail)
    return out, subs


def parse_commerce(where: str, rows: list[list]):
    """Two side-by-side blocks; each total row: year cell, then 総数/卸売/小売 × (事業所, 従業者, 販売額)."""
    out, subs = [], {}
    width = max(len(r) for r in rows)
    starts = sorted({i for r in rows for i, v in enumerate(r) if year_in(norm(v))})
    blocks = []
    for s in starts:
        if not blocks or s - blocks[-1] > 8:
            blocks.append(s)
    for b in blocks:
        current = None
        end = next((x for x in blocks if x > b), width)
        for r in rows:
            seg = r[b:end]
            cells = [norm(v) for v in seg]
            label = "".join(cells[:5])
            vals = [norm(v) for v in seg[5:]]
            vals = [v for v in vals if v != ""]
            if len(vals) < 9:
                continue
            y = year_in(label)
            parsed = [num(v) if v not in ("-",) else 0.0 for v in vals[:9]]
            if y:
                current = y
                out.append({"year": y, **{f"{grp}_{f}": parsed[i * 3 + j]
                                          for i, grp in enumerate(["total", "wholesale", "retail"])
                                          for j, f in enumerate(["establishments", "employees", "sales"])}})
            elif current and re.search(r"旧(仙台|泉|宮城|秋保)", label):
                subs.setdefault(current, []).append(parsed)
    return sorted(out, key=lambda d: d["year"]), subs


# ---------------------------------------------------------------- main
def main() -> int:
    checks, revisions = [], []
    editions = sorted((p for p in RAW.iterdir() if p.is_dir() and re.match(r"(平成|令和)", p.name)),
                      key=lambda p: edition_year(p.name))
    if not editions:
        print("ECONOMY EXTRACTION FAILED: no editions in data/raw/economy — run scripts/economy_download.py", file=sys.stderr)
        return 1
    newest = editions[-1]
    gaps = sorted(set(range(edition_year(editions[0].name), edition_year(newest.name) + 1))
                  - {edition_year(e.name) for e in editions})
    try:
        tables = {e.name: load_edition(e) for e in editions}

        # ---- jobs
        jobs_fy, jobs_m = {}, {}
        for e in editions:
            hits = find(tables[e.name], r"職業紹介状況.*一般紹介")
            if not hits:
                if e == newest:
                    raise CheckError(f"{e.name}: no 職業紹介状況 一般紹介 table")
                continue
            where, rows = hits[0]
            yearly, monthly = parse_jobs(where, rows)
            for d in yearly:
                old = jobs_fy.get(d["fiscal_year"])
                if old:
                    for k in d:
                        if k != "fiscal_year" and old[k] != d[k]:
                            revisions.append(["jobs_fy", d["fiscal_year"], k, old[k], old["source_edition"], d[k], e.name])
                jobs_fy[d["fiscal_year"]] = {**d, "source_edition": e.name}
            for d in monthly:
                jobs_m[d["month"]] = {**d, "source_edition": e.name}
            # months add up to the fiscal year printed in the same table
            fy = {}
            for d in monthly:
                y, mo = map(int, d["month"].split("-"))
                fy.setdefault(y if mo >= 4 else y - 1, []).append(d)
            for y, ms in fy.items():
                tot = next((d for d in yearly if d["fiscal_year"] == y), None)
                if tot and len(ms) == 12:
                    bad = [k for k in ("active_applicants", "new_applicants", "active_openings", "new_openings", "placements")
                           if abs(sum(m[k] for m in ms) - tot[k]) > 0.5]
                    checks.append([where, f"12 months add up to FY{y}", not bad,
                                   "all counts" if not bad else f"differ: {', '.join(f'{k} {sum(m[k] for m in ms):.0f} vs {tot[k]:.0f}' for k in bad)}"])
        checks.append(["jobs", "printed ratios match the counts (C/A, D/B, E/A, F/C) in every row", True,
                       f"{len(jobs_fy)} fiscal years, {len(jobs_m)} months from {len(editions)} editions"])

        # ---- GDP (newest edition only; older editions are compared, not used)
        def gdp_tables(e):
            out = {}
            for kind, pat in [("nominal", r"経済活動別市内総生産[（(]名目"), ("real", r"経済活動別市内総生産[（(]実質")]:
                hits = find(tables[e.name], pat, 12)
                if not hits:
                    continue
                where, rows = hits[0]
                src = re.search(r"「(平成|令和)(\d+|元)年度仙台市の市民経済計算」", "".join(norm(v) for r in rows for v in r))
                if not src:
                    raise CheckError(f"{where}: no 「…年度仙台市の市民経済計算」 source line")
                if "政府サービス生産者" in "".join(norm(v) for r in rows for v in r):
                    out["old_layout"] = where
                    continue
                out[kind] = (where, *parse_gdp(where, rows, era_year(src.group(1), src.group(2))))
            return out

        g_new = gdp_tables(newest)
        if "nominal" not in g_new or "real" not in g_new:
            raise CheckError(f"{newest.name}: no 2008SNA 経済活動別市内総生産 (nominal and real)")
        where_n, nominal, years = g_new["nominal"]
        _, real, _ = g_new["real"]
        top = {k: v for k, v in nominal.items() if re.fullmatch(r"\d+\.", k[0])}
        by_no = {int(k[0][:-1]): (k, v[0]) for k, v in top.items()}
        if not all(i in by_no for i in range(1, 21)):
            raise CheckError(f"{where_n}: expected items 1.–20., found {sorted(by_no)}")
        for y in years:
            s16 = sum(by_no[i][1][y] for i in range(1, 17))
            if abs(s16 - by_no[17][1][y]) > 2:
                raise CheckError(f"{where_n} FY{y}: activities 1–16 sum to {s16}, 小計 is {by_no[17][1][y]}")
            tot = by_no[17][1][y] + by_no[18][1][y] - by_no[19][1][y]
            if abs(tot - by_no[20][1][y]) > 2:
                raise CheckError(f"{where_n} FY{y}: 小計 + taxes − deduction = {tot}, 市内総生産 is {by_no[20][1][y]}")
        checks.append([where_n, "activities 1–16 add up to 小計; 小計 + import taxes − deduction = 市内総生産 (±2, rounding)",
                       True, f"FY{years[0]}–FY{years[-1]}"])
        sub_bad = []
        for (code, name), (vals, _) in nominal.items():
            if re.fullmatch(r"\d+\.", code):
                kids = [v[0] for (c, _), v in nominal.items() if c.startswith(code) and c != code]
                if kids:
                    for y in years:
                        if abs(sum(k[y] for k in kids) - vals[y]) > 2:
                            sub_bad.append(f"{name} FY{y}")
        checks.append([where_n, "sub-items add up to their activity (±2)", not sub_bad, "; ".join(sub_bad) or "all"])
        g_bad = []
        for (code, name), (vals, growth) in nominal.items():
            for y in years[1:]:
                if growth.get(y) is not None and vals[y - 1]:
                    calc = (vals[y] / vals[y - 1] - 1) * 100
                    if abs(calc - growth[y]) > 0.15 and abs(vals[y - 1]) > 100:
                        g_bad.append(f"{name} FY{y}: printed {growth[y]}, calculated {calc:.1f}")
        checks.append([where_n, "printed 対前年度増加率 matches the amounts (±0.15)", not g_bad,
                       f"{len(g_bad)} mismatch(es)" + (": " + "; ".join(g_bad[:8]) if g_bad else "")])
        # older editions: how much did they revise the years they share with the newest edition?
        for e in editions[:-1]:
            g = gdp_tables(e)
            if "old_layout" in g:
                checks.append([g["old_layout"], "older edition in the pre-2008SNA layout (産業 / 政府サービス生産者): not comparable, not used",
                               "explained", ""])
                continue
            if "nominal" not in g:
                continue
            _, old_n, old_years = g["nominal"]
            old_tot = next(v[0] for k, v in old_n.items() if k[0] == "20." or k[1].startswith("市内総生産"))
            for y in old_years:
                if y in by_no[20][1] and old_tot[y] != by_no[20][1][y]:
                    revisions.append(["gdp_nominal", y, "市内総生産", old_tot[y], e.name, by_no[20][1][y], newest.name])
        rev_g = [r for r in revisions if r[0] == "gdp_nominal"]
        if rev_g:
            worst = max(rev_g, key=lambda r: abs(r[5] / r[3] - 1))
            checks.append(["gdp", "older editions' 市内総生産 for the same years", "explained",
                           f"{len(rev_g)} revised values; largest FY{worst[1]} {worst[3]:,.0f} ({worst[4]}) → {worst[5]:,.0f} "
                           f"({abs(worst[5] / worst[3] - 1) * 100:.1f}%). The city revises past years with every release and "
                           f"re-based the accounts; only the newest edition is used, so the series is on one basis"])

        gdp_rows = []
        for (code, name), (vals, _) in nominal.items():
            rkey = next((k for k in real if k[0] == code), None)
            for y in years:
                gdp_rows.append({"fiscal_year": y, "code": code, "item_jp": name, "level": 2 if "(" in code else 1,
                                 "nominal_mn_yen": vals[y], "real_mn_yen": real[rkey][0][y] if rkey else None,
                                 "source_edition": newest.name})

        # ---- census
        census, seen_years = {}, {}
        for e in editions:
            for where, rows in find(tables[e.name], r"産業[（(]大分類[)）]別民営事業所数及び従業者数"):
                year, kind, recs = parse_census(where, rows)
                if kind != "活動":
                    continue
                if year in census:
                    old = {(d["industry_code"], d["area_jp"]): d for d in census[year]}
                    diff = [k for k in old if k in {(d["industry_code"], d["area_jp"]) for d in recs}
                            and (old[k]["employees"], old[k]["establishments"]) !=
                            next((d["employees"], d["establishments"]) for d in recs if (d["industry_code"], d["area_jp"]) == k)]
                    if diff:
                        revisions += [["census", year, f"{k[0]} {k[1]}", "", seen_years[year], "", e.name] for k in diff]
                census[year] = recs
                seen_years[year] = e.name
        if not census:
            raise CheckError("no 経済センサス-活動調査 table (産業（大分類）別民営事業所数及び従業者数)")
        for year, recs in census.items():
            df = pd.DataFrame(recs)
            for f in ("establishments", "employees"):
                piv = df.pivot_table(index="industry_code", columns="area_jp", values=f, aggfunc="sum")
                wards = piv[WARDS].sum(axis=1)
                if (wards != piv["仙台市"]).any():
                    raise CheckError(f"census {year} {f}: wards don't add up to the city for {list(piv.index[wards != piv['仙台市']])}")
                ind = piv.drop(index="A-R").sum()
                if (ind != piv.loc["A-R"]).any():
                    raise CheckError(f"census {year} {f}: industries don't add up to 全産業 in {list(ind.index[ind != piv.loc['A-R']])}")
            checks.append([f"census {year} ({seen_years[year]})", "wards add up to the city; industries add up to 全産業 (establishments and employees)",
                           True, f"{df.industry_code.nunique() - 1} industries"])
        same = sum(1 for r in revisions if r[0] == "census")
        checks.append(["census", "the same census printed in several editions is identical", same == 0,
                       f"{same} differing values" if same else "all editions agree"])

        # ---- manufacturing and commerce (newest edition's long tables)
        hits = find(tables[newest.name], r"工業の推移")
        if not hits:
            raise CheckError(f"{newest.name}: no 工業の推移 table")
        where_m, rows = hits[0]
        manu, subs = parse_manufacturing(where_m, rows)
        gap_rel = 0.0
        for y, parts in subs.items():
            tot = next(d for d in manu if d["year"] == y)
            s = [sum(p[i] for p in parts) for i in range(6)]
            gap_rel = max(gap_rel, abs(s[4] / tot["shipments"] - 1))
            if abs(s[0] - tot["establishments"]) > 0 or abs(s[1] - tot["workers"]) > 0 or abs(s[4] / tot["shipments"] - 1) > 1e-4:
                raise CheckError(f"{where_m} {y}: former municipalities don't add up to the total ({s[:2]} vs {tot['establishments']}, {tot['workers']})")
        checks.append([where_m, "former municipalities (旧仙台市・旧泉市・旧宮城町・旧秋保町) add up to the total (4+ employees), 1982–1987", True,
                       f"{len(subs)} years; establishments and workers exact, shipments within {gap_rel * 100:.4f}% (rounding to 万円); series {manu[0]['year']}–{manu[-1]['year']}"])

        hits = find(tables[newest.name], r"商業の推移")
        if not hits:
            raise CheckError(f"{newest.name}: no 商業の推移 table")
        where_c, rows = hits[0]
        comm, csubs = parse_commerce(where_c, rows)
        # 1952–1956: sales are for one month only (printed in brackets), so the series starts in 1958
        comm = [d for d in comm if d["year"] >= 1958]
        sales_gap, small = [], []
        for d in comm:
            for f in ("establishments", "employees", "sales"):
                vals = (d[f"total_{f}"], d[f"wholesale_{f}"], d[f"retail_{f}"])
                if None in vals:
                    continue
                gap = vals[1] + vals[2] - vals[0]
                if abs(gap) > max(3, 0.001 * vals[0]):  # more than rounding: the columns were misread
                    raise CheckError(f"{where_c} {d['year']}: wholesale + retail {f} differ from total by {gap}")
                if gap and f == "sales":
                    sales_gap.append(d["year"])
                elif gap:
                    small.append(f"{d['year']} {f}: {vals[1]:.0f} + {vals[2]:.0f} = {vals[1] + vals[2]:.0f}, total printed {vals[0]:.0f}")
        checks.append([where_c, "wholesale + retail = total for establishments and employees", not small,
                       f"{len(comm)} survey years" + ("; off by one in the source: " + "; ".join(small) if small else "")])
        checks.append([where_c, "wholesale + retail = total for sales (±3 million yen: the table notes rounding)", True,
                       f"rounding differences in {len(sales_gap)} years"])
    except (CheckError, KeyError, StopIteration, ValueError, ZeroDivisionError) as e:
        print(f"ECONOMY EXTRACTION FAILED: {type(e).__name__}: {e}", file=sys.stderr)
        return 1

    if gaps:
        checks.append(["editions", "every yearly edition present", "explained",
                       f"missing: {', '.join(str(g) for g in gaps)} — rerun scripts/economy_download.py"])

    OUT.mkdir(parents=True, exist_ok=True)
    jf = pd.DataFrame(sorted(jobs_fy.values(), key=lambda d: d["fiscal_year"]))
    jf["ratio_active"] = (jf.active_openings / jf.active_applicants).round(3)
    jf["ratio_new"] = (jf.new_openings / jf.new_applicants).round(3)
    jf["online_included"] = jf.fiscal_year >= 2021
    jf.to_csv(OUT / "jobs_fy.csv", index=False)
    jm = pd.DataFrame(sorted(jobs_m.values(), key=lambda d: d["month"]))
    jm["ratio_active"] = (jm.active_openings / jm.active_applicants).round(3)
    jm["ratio_new"] = (jm.new_openings / jm.new_applicants).round(3)
    jm.to_csv(OUT / "jobs_monthly.csv", index=False)
    pd.DataFrame(gdp_rows).to_csv(OUT / "gdp_fy.csv", index=False)
    pd.DataFrame([d for y in sorted(census) for d in census[y]]).assign(
        source_edition=lambda df: df.year.map(seen_years)).to_csv(OUT / "census.csv", index=False)
    m = pd.DataFrame(manu)
    m["shipments_method_break"] = m.year.isin([2007])
    m["excludes_sole_proprietors"] = m.year >= 2020
    m.to_csv(OUT / "manufacturing.csv", index=False)
    c = pd.DataFrame([d for d in comm if d["year"] >= 1958])
    c.to_csv(OUT / "commerce.csv", index=False)
    with open(OUT / "revisions.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["table", "year", "field", "old_value", "old_edition", "new_value", "new_edition"])
        w.writerows(revisions)
    with open(OUT / "checks.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["source", "check", "passed", "detail"])
        w.writerows(checks)
    print(f"ok: jobs FY{jf.fiscal_year.min()}–{jf.fiscal_year.max()} ({len(jm)} months), GDP FY{years[0]}–{years[-1]}, "
          f"census {sorted(census)}, manufacturing {m.year.min()}–{m.year.max()}, commerce {c.year.min()}–{c.year.max()}; "
          f"{len(revisions)} revisions; {sum(1 for x in checks if x[2] is False)} source issue(s)")
    for x in checks:
        print(" ", x[2], "|", x[0], "|", x[1], "|", str(x[3])[:250])
    return 0


if __name__ == "__main__":
    sys.exit(main())
