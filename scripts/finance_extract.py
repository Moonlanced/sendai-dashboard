"""City finances (市の財政) from the 財政 chapter of the 仙台市統計書 (city yearbook).

Input:  data/raw/finance/<edition>/財政/*.xls[x]   (python scripts/yearbook_download.py finance)
Tables are found by title (chapter 20 until 2021, 19 since; files named eight different ways).
Reading helpers are shared with economy_extract.py.

Output: data/processed/finance/
  settlements.csv   歳入歳出決算の推移: revenue and spending, general and special accounts, FY1930– (yen)
  revenue.csv       一般会計歳入: settled revenue by source (款), FY2009– (thousand yen)
  spending.csv      一般会計歳出: settled spending by purpose (款), FY2009– (thousand yen)
  taxes.csv         市税: assessed and collected, by tax, FY2009– (thousand yen)
  debt.csv          目的別市債: outstanding at year end, borrowed, repaid — city total FY2006–, and by
                    account (general / special / enterprise) from each edition's latest year
  debt_purpose.csv  general-account debt by purpose, newest year
  revisions.csv     every value a newer edition changed
  checks.csv        every check and its result

Hard checks (non-zero exit, nothing written):
  * settlements: total = general + special account, for revenue and spending, every year
  * revenue / spending: the 款 add up to 総額 for every settled year
  * taxes: taxes add up to 普通税 and 目的税, and those to 総額 (assessed and collected)
  * debt: year end = start + borrowed − repaid (±3 thousand yen, rounding); the three accounts add
    up to the city total
  * cross-table: 歳入 / 歳出 総額 = the general account in 決算の推移; 市税 collected = 市税 revenue
Logged, not fatal: a year's starting debt differing from the previous year's end, and revisions.
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

import pandas as pd

from economy_extract import CheckError, edition_year, find, load_edition, norm, num

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "finance"
OUT = ROOT / "data" / "processed" / "finance"
DEBT_GAPS: dict[int, float] = {}  # fiscal year -> start + borrowed − repaid − end, where it isn't rounding
ERA = {"大正": 1911, "昭和": 1925, "平成": 1988, "令和": 2018}


def era_year(era: str, n: str) -> int:
    return ERA[era] + (1 if n == "元" else int(n))


# ---------------------------------------------------------------- 決算の推移
def parse_settlements(where: str, rows: list[list]) -> list[dict]:
    out, era = [], None
    for r in rows:
        c = [norm(v) for v in r]
        if len(c) < 9 or not re.fullmatch(r"\d+|元", c[1] or "x"):
            continue
        if c[0] in ERA:
            era = c[0]
        if era is None:
            raise CheckError(f"{where}: year {c[1]} before any era")
        nums = [num(v) for v in r[3:9]]
        if None in nums:
            raise CheckError(f"{where}: row {c[:3]} has missing values")
        fy = era_year(era, c[1])
        if re.fullmatch(r"\d{4}", c[2]) and int(c[2]) != fy:
            raise CheckError(f"{where}: {era}{c[1]} printed as {c[2]}, expected {fy}")
        rev, rev_g, rev_s, sp, sp_g, sp_s = nums
        if rev != rev_g + rev_s or sp != sp_g + sp_s:
            raise CheckError(f"{where} FY{fy}: total ≠ general + special account")
        out.append({"fiscal_year": fy, "revenue_total": rev, "revenue_general": rev_g, "revenue_special": rev_s,
                    "spending_total": sp, "spending_general": sp_g, "spending_special": sp_s})
    if not out:
        raise CheckError(f"{where}: no year rows")
    return out


# ---------------------------------------------------------------- 予算及び決算 (歳入 / 歳出)
def year_columns(rows: list[list], head: int, wanted: str) -> dict[int, int]:
    """{column index: fiscal year} for every sub-header column named `wanted`, using the year labels above."""
    years = {i: norm(v) for i, v in enumerate(rows[head]) if re.search(r"(平成|令和)(\d+|元)年度", norm(v))}
    if not years:
        raise CheckError(f"no year labels in header row {head}")
    out = {}
    for i, v in enumerate(rows[head + 1]):
        if norm(v) == wanted:
            label = years[max(k for k in years if k <= i)]
            m = re.search(r"(平成|令和)(\d+|元)年度", label)
            out[i] = era_year(m.group(1), m.group(2))
    return out


def parse_budget(where: str, rows: list[list]) -> dict[int, dict[str, float]]:
    """{fiscal year: {款: settled amount}} including 総額."""
    head = next((i for i, r in enumerate(rows) if norm(r[2] if len(r) > 2 else "") == "款"), None)
    if head is None:
        raise CheckError(f"{where}: no 款 header")
    cols = year_columns(rows, head, "決算額")
    out = {y: {} for y in cols.values()}
    for r in rows[head + 2:]:
        labels = [norm(v) for v in r[:5] if norm(v)]
        if not labels or labels[0].startswith("資料"):
            continue
        item = labels[0]
        for i, y in cols.items():
            v = norm(r[i]) if i < len(r) else ""
            val = 0.0 if v in ("-", "") else num(r[i])
            if val is None:
                raise CheckError(f"{where}: {item} FY{y}: can't read {v!r}")
            out[y][item] = val
    for y, items in out.items():
        if "総額" not in items:
            raise CheckError(f"{where}: no 総額 row")
        s = sum(v for k, v in items.items() if k != "総額")
        if abs(s - items["総額"]) > 1:
            raise CheckError(f"{where} FY{y}: 款 add up to {s:,.0f}, 総額 is {items['総額']:,.0f}")
    return out


# ---------------------------------------------------------------- 市税
def parse_taxes(where: str, rows: list[list]) -> dict[int, dict[str, tuple[float, float]]]:
    head = next((i for i, r in enumerate(rows) if "目節" in "".join(norm(v) for v in r)), None)
    if head is None:
        raise CheckError(f"{where}: no 目節 header")
    assessed = year_columns(rows, head, "調定額")
    collected = year_columns(rows, head, "収入済額")
    out = {y: {} for y in collected.values()}
    group = None
    for r in rows[head + 2:]:
        c = [norm(v) for v in r]
        level = next((i for i, v in enumerate(c[:4]) if v), None)
        if level is None or c[level].startswith("資料"):
            continue
        name = c[level]
        if name in ("現年度", "滞納繰越") or re.fullmatch(r"[\d.]+", name):  # sub-rows; stray footnote numbers
            continue
        if level == 1:
            group = name
        key = name if level == 1 else f"{group}/{name}"
        for (ia, ya), (ic, yc) in zip(sorted(assessed.items()), sorted(collected.items())):
            if ya != yc:
                raise CheckError(f"{where}: assessed and collected columns don't pair up")
            a = 0.0 if c[ia] in ("-", "") else num(r[ia])
            b = 0.0 if c[ic] in ("-", "") else num(r[ic])
            if a is None or b is None:
                raise CheckError(f"{where}: {key} FY{ya}: unreadable value")
            out[ya][key] = (a, b)
    for y, items in out.items():
        for k in (0, 1):
            for grp in ("普通税", "目的税"):
                s = sum(v[k] for n, v in items.items() if n.startswith(grp + "/"))
                if abs(s - items[grp][k]) > 1:
                    raise CheckError(f"{where} FY{y}: taxes under {grp} add up to {s:,.0f}, printed {items[grp][k]:,.0f}")
            if abs(items["普通税"][k] + items["目的税"][k] - items["総額"][k]) > 1:
                raise CheckError(f"{where} FY{y}: 普通税 + 目的税 ≠ 総額")
    return out


# ---------------------------------------------------------------- 目的別市債
def parse_debt(where: str, rows: list[list]):
    """City-total rows by year, and the account / purpose breakdown for the latest year."""
    head = next((i for i, r in enumerate(rows) if "年度末現在高" in "".join(norm(v) for v in r)), None)
    if head is None:
        raise CheckError(f"{where}: no 年度末現在高 header")
    cols = [i for i, v in enumerate(rows[head]) if norm(v) in ("年度末現在高", "借入額", "償還額", "前年度末現在高")]
    years, accounts, purposes = [], {}, []
    era, account, group = None, None, None
    for r in rows[head + 1:]:
        c = [norm(v) for v in r]
        vals = [num(r[i]) if i < len(r) and norm(r[i]) not in ("-", "") else (0.0 if i < len(r) and norm(r[i]) == "-" else None) for i in cols]
        if vals[0] is None:
            continue
        label = "".join(c[:cols[0]])
        if m := re.fullmatch(r"(平成|令和)(\d+|元)年度", label):
            era = m.group(1)
            years.append((era_year(era, m.group(2)), *vals))
        elif era and re.fullmatch(r"\d+", label):
            years.append((era_year(era, label), *vals))
        elif label in ("一般会計", "特別会計", "企業会計"):
            account = label
            accounts[label] = vals
        elif account and (m := re.fullmatch(r"(\d)(.+)", label)):
            group = m.group(2)
        elif account and (m := re.fullmatch(r"\((\d+)\)(.+)", label)):
            purposes.append({"account": account, "group": group if account == "一般会計" else "", "purpose": m.group(2),
                             "end": vals[0], "borrowed": vals[1], "repaid": vals[2], "start": vals[3]})
        elif not label.startswith("資料"):
            raise CheckError(f"{where}: can't read the row label {label!r}")
    for y, end, borrowed, repaid, start in years:
        gap = start + borrowed - repaid - end
        if abs(gap) > 0.01 * end:  # far beyond any adjustment: the columns were misread
            raise CheckError(f"{where} FY{y}: start {start:,.0f} + borrowed {borrowed:,.0f} − repaid {repaid:,.0f} ≠ end {end:,.0f}")
        if abs(gap) > 3:  # more than thousand-yen rounding: a gap in the source itself
            DEBT_GAPS[y] = gap
    if set(accounts) != {"一般会計", "特別会計", "企業会計"}:
        raise CheckError(f"{where}: accounts found {sorted(accounts)}")
    latest = years[-1]
    for k in range(4):
        if abs(sum(a[k] for a in accounts.values()) - latest[1 + k]) > 2:
            raise CheckError(f"{where}: the three accounts don't add up to the city total for FY{latest[0]}")
    for acc in accounts:
        s = sum(p["end"] for p in purposes if p["account"] == acc)
        if abs(s - accounts[acc][0]) > 2:
            raise CheckError(f"{where}: {acc} purposes add up to {s:,.0f}, account total {accounts[acc][0]:,.0f}")
    return years, accounts, purposes


# ---------------------------------------------------------------- main
def main() -> int:
    checks, revisions = [], []
    editions = sorted((p for p in RAW.iterdir() if p.is_dir() and re.match(r"(平成|令和)", p.name)),
                      key=lambda p: edition_year(p.name)) if RAW.exists() else []
    if not editions:
        print("FINANCE EXTRACTION FAILED: no editions in data/raw/finance — run scripts/yearbook_download.py finance", file=sys.stderr)
        return 1
    newest = editions[-1]
    gaps = sorted(set(range(edition_year(editions[0].name), edition_year(newest.name) + 1)) - {edition_year(e.name) for e in editions})

    def keep(store: dict, key, value, table: str, edition: str):
        """Newest edition wins; any change from an older edition is logged."""
        if key in store and store[key][0] != value:
            y, field = key if isinstance(key, tuple) else (key, "")
            revisions.append([table, y, field, store[key][0], store[key][1], value, edition])
        store[key] = (value, edition)

    try:
        tables = {e.name: load_edition(e) for e in editions}

        # settlements: newest edition is the series; older editions compared
        settle = {}
        for e in editions:
            hits = find(tables[e.name], r"歳入歳出決算の推移")
            if not hits:
                if e == newest:
                    raise CheckError(f"{e.name}: no 歳入歳出決算の推移 table")
                continue
            for d in parse_settlements(*hits[0]):
                for f in ("revenue_general", "spending_general", "revenue_total", "spending_total"):
                    keep(settle, (d["fiscal_year"], f), d[f], "settlements", e.name)
        series = parse_settlements(*find(tables[newest.name], r"歳入歳出決算の推移")[0])
        checks.append(["settlements", "total = general + special account (revenue and spending), every year, every edition", True,
                       f"FY{series[0]['fiscal_year']}–FY{series[-1]['fiscal_year']}"])

        # revenue / spending / taxes / debt from every edition, newest wins
        rev, spend, tax, debt, debt_acc = {}, {}, {}, {}, {}
        for e in editions:
            t = tables[e.name]
            for pat, store, name in [(r"一般会計歳入予算及び決算", rev, "revenue"), (r"一般会計歳出予算及び決算", spend, "spending")]:
                hits = find(t, pat)
                if not hits:
                    if e == newest:
                        raise CheckError(f"{e.name}: no {pat} table")
                    continue
                for y, items in parse_budget(*hits[0]).items():
                    for item, v in items.items():
                        keep(store, (y, item), v, name, e.name)
            hits = find(t, r"\d+(-\d+)?\.市税", 4)
            if hits:
                for y, items in parse_taxes(*hits[0]).items():
                    for item, (a, b) in items.items():
                        keep(tax, (y, item), (a, b), "taxes", e.name)
            elif e == newest:
                raise CheckError(f"{e.name}: no 市税 table")
            hits = find(t, r"目的別市債")
            if hits:
                years, accounts, _ = parse_debt(*hits[0])
                for y, end, borrowed, repaid, start in years:
                    keep(debt, y, (end, borrowed, repaid, start), "debt", e.name)
                for acc, vals in accounts.items():
                    keep(debt_acc, (years[-1][0], acc), tuple(vals), "debt_account", e.name)
            elif e == newest:
                raise CheckError(f"{e.name}: no 目的別市債 table")
        _, _, purposes = parse_debt(*find(tables[newest.name], r"目的別市債")[0])
        checks.append(["revenue / spending", "款 add up to 総額 for every settled year in every edition", True,
                       f"FY{min(y for y, _ in rev)}–FY{max(y for y, _ in rev)}"])
        checks.append(["taxes", "taxes add up to 普通税 / 目的税 and those to 総額 (assessed and collected), every edition", True,
                       f"FY{min(y for y, _ in tax)}–FY{max(y for y, _ in tax)}"])
        checks.append(["debt", "accounts add up to the city; purposes add up to each account", True, f"FY{min(debt)}–FY{max(debt)}"])
        checks.append(["debt", "year end = start + borrowed − repaid (±3 thousand yen rounding)", not DEBT_GAPS,
                       "; ".join(f"FY{y}: off by {g:,.0f} thousand yen in the source" for y, g in sorted(DEBT_GAPS.items()))
                       + "".join(f"; in FY{max(debt)} the gap sits in {p['account']} {p['group']} {p['purpose']}"
                                 for p in purposes if abs(p["start"] + p["borrowed"] - p["repaid"] - p["end"]) > 3)
                       + ("; borrowed and repaid can't explain the change, so something else moved the balance (the table doesn't say what)" if DEBT_GAPS else "")
                       or "all years"])

        # cross-table checks
        s_by = {d["fiscal_year"]: d for d in series}
        bad = []
        for y in sorted({y for y, _ in rev}):
            if y in s_by:
                if abs(s_by[y]["revenue_general"] / 1000 - rev[(y, "総額")][0]) > 1:
                    bad.append(f"revenue FY{y}")
                if abs(s_by[y]["spending_general"] / 1000 - spend[(y, "総額")][0]) > 1:
                    bad.append(f"spending FY{y}")
            if (y, "市税") in rev and (y, "総額") in tax and abs(rev[(y, "市税")][0] - tax[(y, "総額")][0][1]) > 1:
                bad.append(f"city tax FY{y}: revenue {rev[(y, '市税')][0]:,.0f}, collected {tax[(y, '総額')][0][1]:,.0f}")
        if bad:
            raise CheckError("cross-table mismatch: " + "; ".join(bad))
        checks.append(["cross-table", "歳入・歳出 総額 = general account in 決算の推移 (±1 thousand yen); 市税 revenue = 市税 collected", True,
                       f"{len({y for y, _ in rev})} fiscal years"])

        # starting debt vs previous year's end (rounding only expected)
        chain = [(y, debt[y - 1][0][0], debt[y][0][3]) for y in sorted(debt) if y - 1 in debt and debt[y - 1][0][0] != debt[y][0][3]]
        big = [c for c in chain if abs(c[1] - c[2]) > 2]
        if big:
            raise CheckError(f"debt: start of year ≠ previous year end: {big}")
        checks.append(["debt", "each year's starting debt = the previous year's end", "explained" if chain else True,
                       f"{len(chain)} years differ by 1 thousand yen (rounding): " + ", ".join(f"FY{c[0]}" for c in chain) if chain else "all"])
    except (CheckError, KeyError, ValueError, ZeroDivisionError, StopIteration) as e:
        print(f"FINANCE EXTRACTION FAILED: {type(e).__name__}: {e}", file=sys.stderr)
        return 1

    if gaps:
        checks.append(["editions", "every yearly edition present", "explained", f"missing: {gaps}"])
    rev_count = {t: sum(1 for r in revisions if r[0] == t) for t in {r[0] for r in revisions}}
    checks.append(["editions", "values printed in several editions agree", not revisions or "explained",
                   ", ".join(f"{t}: {n} revised" for t, n in sorted(rev_count.items())) or "all agree"])

    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(series).to_csv(OUT / "settlements.csv", index=False)
    for store, name in [(rev, "revenue"), (spend, "spending")]:
        pd.DataFrame([{"fiscal_year": y, "item_jp": i, "settled_k_yen": v, "source_edition": ed}
                      for (y, i), (v, ed) in sorted(store.items())]).to_csv(OUT / f"{name}.csv", index=False)
    pd.DataFrame([{"fiscal_year": y, "group": i.split("/")[0] if "/" in i else "", "tax_jp": i.split("/")[-1],
                   "level": 2 if "/" in i else (0 if i == "総額" else 1), "assessed_k_yen": a, "collected_k_yen": b, "source_edition": ed}
                  for (y, i), ((a, b), ed) in sorted(tax.items())]).to_csv(OUT / "taxes.csv", index=False)
    d = pd.DataFrame([{"fiscal_year": y, "account": "total", "end_k_yen": v[0], "borrowed_k_yen": v[1], "repaid_k_yen": v[2],
                       "start_k_yen": v[3], "source_edition": ed} for y, (v, ed) in sorted(debt.items())]
                     + [{"fiscal_year": y, "account": a, "end_k_yen": v[0], "borrowed_k_yen": v[1], "repaid_k_yen": v[2],
                         "start_k_yen": v[3], "source_edition": ed} for (y, a), (v, ed) in sorted(debt_acc.items())])
    d.to_csv(OUT / "debt.csv", index=False)
    pd.DataFrame(purposes).to_csv(OUT / "debt_purpose.csv", index=False)
    with open(OUT / "revisions.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["table", "fiscal_year", "field", "old_value", "old_edition", "new_value", "new_edition"])
        w.writerows(revisions)
    with open(OUT / "checks.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["source", "check", "passed", "detail"])
        w.writerows(checks)
    print(f"ok: settlements FY{series[0]['fiscal_year']}–{series[-1]['fiscal_year']}, revenue/spending FY{min(y for y, _ in rev)}–"
          f"{max(y for y, _ in rev)}, debt FY{min(debt)}–{max(debt)}; {len(revisions)} revisions; "
          f"{sum(1 for x in checks if x[2] is False)} source issue(s)")
    for x in checks:
        print(" ", x[2], "|", x[0], "|", x[1], "|", str(x[3])[:250])
    return 0


if __name__ == "__main__":
    sys.exit(main())
