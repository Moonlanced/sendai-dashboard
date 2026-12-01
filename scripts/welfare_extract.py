"""Ageing, long-term care and public assistance in Sendai, from the 社会福祉 chapter of the 仙台市統計書.

Input:  data/raw/children/<edition>/社会福祉/*.xls[x]   (same download as the children page:
        python scripts/yearbook_download.py children)
Tables are found by title; reading helpers are shared with economy_extract.py.

Output: data/processed/welfare/
  care_certified.csv   要支援・要介護者数 by care level, fiscal-year end, city and wards (wards: each edition's latest year)
  care_benefits.csv    介護保険 benefits paid (thousand yen) by service group and service, fiscal year
  assistance.csv       生活保護: households by type, persons, rate per 1,000 residents, fiscal-year average; wards
  revisions.csv, checks.csv

Hard checks (non-zero exit):
  * care levels add up to the total; wards add up to the city
  * benefits: services add up to their group, groups to the total
  * public assistance: household types add up to the total (±3) and wards to the city (±2): the figures
    are rounded fiscal-year averages, so small gaps are logged as rounding
Values printed in several editions are compared; differences are logged in revisions.csv.
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

import pandas as pd

from economy_extract import CheckError, edition_year, find, load_edition, norm
from economy_extract import num as _num


def num(v):
    """Numbers as printed; a leading 'r' marks a revised figure in the source."""
    s = norm(v)
    return _num(s[1:]) if s.startswith("r") else _num(v)

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "children"
OUT = ROOT / "data" / "processed" / "welfare"
ERA = {"平成": 1988, "令和": 2018}
WARDS = ["青葉区", "宮城野区", "若林区", "太白区", "泉区"]
LEVELS = ["要支援1", "要支援2", "要介護1", "要介護2", "要介護3", "要介護4", "要介護5"]
ROUNDING: list[str] = []  # household-type rows that miss the total by rounding (fiscal-year averages)
HOUSEHOLDS = ["高齢者世帯", "母子世帯", "傷病・障害者世帯", "その他の世帯"]


class Years:
    """Reads '平成20年度', '21', '令和元年度平均' … carrying the era from row to row."""

    def __init__(self, where: str):
        self.where, self.era = where, None

    def __call__(self, label: str) -> int | None:
        label = re.sub(r"\d\)$", "", label)  # footnote markers: 平成23年度1)
        if m := re.fullmatch(r"(平成|令和)(\d+|元)年度?(平均)?", label):
            self.era = m.group(1)
            return ERA[self.era] + (1 if m.group(2) == "元" else int(m.group(2)))
        if self.era and re.fullmatch(r"\d+|元", label):
            y = ERA[self.era] + (1 if label == "元" else int(label))
            if self.era == "平成" and y > 2019:
                raise CheckError(f"{self.where}: 平成{label} is after the era ended")
            return y
        return None


def parse_certified(where: str, rows: list[list]):
    head = next((i for i, r in enumerate(rows) if "要支援1" in [norm(v) for v in r]), None)
    if head is None:
        raise CheckError(f"{where}: no 要支援1 header")
    cols = {norm(v): j for j, v in enumerate(rows[head]) if norm(v)}
    yr, years, wards = Years(where), {}, {}
    for r in rows[head + 1:]:
        label = norm(r[0])
        if not label or label.startswith("資料"):
            continue
        vals = {k: num(r[cols[k]]) for k in ["総数"] + LEVELS}
        if None in vals.values():
            raise CheckError(f"{where} {label}: missing value")
        if sum(vals[k] for k in LEVELS) != vals["総数"]:
            raise CheckError(f"{where} {label}: care levels add up to {sum(vals[k] for k in LEVELS)}, 総数 {vals['総数']}")
        if label in WARDS:
            wards[label] = vals
        elif (y := yr(label)) is not None:
            years[y] = vals
        else:
            raise CheckError(f"{where}: can't read the row label {label!r}")
    last = max(years)
    for k in vals:
        if sum(w[k] for w in wards.values()) != years[last][k]:
            raise CheckError(f"{where}: wards don't add up to the city for {k} (FY{last})")
    return years, wards, last


def parse_benefits(where: str, rows: list[list]):
    """{fy: {('total'|group, service|''): value}}."""
    head = next((i for i, r in enumerate(rows) if sum(1 for v in r if re.search(r"(平成|令和)(\d+|元)年度", norm(v))) >= 2), None)
    if head is None:
        raise CheckError(f"{where}: no year header")
    yr = Years(where)
    cols = {j: yr(norm(v)) for j, v in enumerate(rows[head]) if re.search(r"(平成|令和)(\d+|元)年度", norm(v))}
    out = {y: {} for y in cols.values()}
    group = None
    for r in rows[head + 1:]:
        label = "".join(norm(v) for v in r[:min(cols)])
        if not label or label.startswith("資料"):
            continue
        vals = {y: num(r[j]) if norm(r[j]) not in ("-", "") else (0.0 if norm(r[j]) == "-" else None) for j, y in cols.items()}
        if all(v is None for v in vals.values()):
            group = re.sub(r"[（(].*?[)）]", "", label)  # 居宅介護（介護予防）サービス → 居宅介護サービス
            continue
        if any(v is None for v in vals.values()):
            raise CheckError(f"{where} {label}: missing value")
        key = ("total", "") if group is None and label == "総数" else (group, "" if label == "総数" else label)
        for y, v in vals.items():
            out[y][key] = v
    for y, items in out.items():
        groups = {g for g, s in items if g != "total"}
        if not groups:
            raise CheckError(f"{where}: no service groups")
        for g in groups:
            s = sum(v for (gg, sv), v in items.items() if gg == g and sv)
            if abs(s - items[(g, "")]) > 1:
                raise CheckError(f"{where} FY{y}: {g} services add up to {s:,.0f}, group total {items[(g, '')]:,.0f}")
        s = sum(items[(g, "")] for g in groups)
        if abs(s - items[("total", "")]) > 1:
            raise CheckError(f"{where} FY{y}: groups add up to {s:,.0f}, 総数 {items[('total', '')]:,.0f}")
    return out


def parse_assistance(where: str, rows: list[list]):
    head = next((i for i, r in enumerate(rows) if "高齢者世帯" in [norm(v) for v in r]), None)
    if head is None:
        raise CheckError(f"{where}: no 高齢者世帯 header")
    hcols = {norm(v): j for j, v in enumerate(rows[head]) if norm(v)}
    total_col = hcols["総数"]
    yr, years, wards = Years(where), {}, {}
    for r in rows[head + 1:]:
        label = "".join(norm(v) for v in r[:total_col])
        if not label or label.startswith("資料"):
            continue
        nums = [num(v) for v in r[total_col:]]
        nums = [n for n in nums if n is not None]
        if len(nums) < 7:
            continue
        rec = {"households": nums[0], **{h: nums[1 + i] for i, h in enumerate(HOUSEHOLDS)}, "persons": nums[5], "rate_per_1000": nums[6]}
        gap = sum(rec[h] for h in HOUSEHOLDS) - rec["households"]
        if abs(gap) > 3:  # each figure is a rounded fiscal-year average, so small gaps are rounding
            raise CheckError(f"{where} {label}: household types add up to {rec['households'] + gap}, total {rec['households']}")
        if abs(gap) > 0.5:
            ROUNDING.append(f"{where.split('/')[0]} {label}: {gap:+.0f}")
        if label in WARDS:
            wards[label] = rec
        elif (y := yr(label)) is not None:
            years[y] = rec
        else:
            raise CheckError(f"{where}: can't read the row label {label!r}")
    last = max(years)
    for k in ("households", "persons"):
        s = sum(w[k] for w in wards.values())
        if abs(s - years[last][k]) > 2:  # fiscal-year averages: ward averages can differ by rounding
            raise CheckError(f"{where}: wards add up to {s} {k}, city {years[last][k]} (FY{last})")
    return years, wards, last


def main() -> int:
    editions = sorted((p for p in RAW.iterdir() if p.is_dir() and re.match(r"(平成|令和)", p.name)),
                      key=lambda p: edition_year(p.name)) if RAW.exists() else []
    if not editions:
        print("WELFARE EXTRACTION FAILED: no editions — run scripts/yearbook_download.py children", file=sys.stderr)
        return 1
    newest = editions[-1]
    cert, cert_w, ben, asst, asst_w, revisions = {}, {}, {}, {}, {}, []

    def keep(store, key, value, table, edition):
        if key in store and store[key][0] != value:
            revisions.append([table, key if not isinstance(key, tuple) else key[0], str(key[1:]) if isinstance(key, tuple) else "",
                              store[key][0], store[key][1], value, edition])
        store[key] = (value, edition)

    try:
        for e in editions:
            t = [x for x in load_edition(e) if "/社会福祉/" in x[0]]
            for pattern, kind in [(r"要支援・要介護者数", "cert"), (r"保険給付状況", "ben"), (r"被保護実世帯数", "asst")]:
                hits = find(t, pattern, 6)
                if not hits:
                    if e == newest:
                        raise CheckError(f"{e.name}: no table matching {pattern}")
                    continue
                where, rows = hits[0]
                if kind == "cert":
                    years, wards, last = parse_certified(where, rows)
                    for y, v in years.items():
                        keep(cert, y, v, "care_certified", e.name)
                    cert_w[last] = (wards, e.name)
                elif kind == "ben":
                    for y, items in parse_benefits(where, rows).items():
                        for key, v in items.items():
                            keep(ben, (y, *key), v, "care_benefits", e.name)
                else:
                    years, wards, last = parse_assistance(where, rows)
                    for y, v in years.items():
                        keep(asst, y, v, "assistance", e.name)
                    asst_w[last] = (wards, e.name)
    except (CheckError, KeyError, IndexError, ValueError) as e:
        print(f"WELFARE EXTRACTION FAILED: {type(e).__name__}: {e}", file=sys.stderr)
        return 1

    checks = [
        ["care_certified", "care levels add up to 総数; wards add up to the city", True, f"FY{min(cert)}–FY{max(cert)}"],
        ["care_benefits", "services add up to their group; groups add up to 総数", True, f"FY{min(k[0] for k in ben)}–FY{max(k[0] for k in ben)}"],
        ["assistance", "household types add up to the total (±3); wards add up to the city (±2): all are rounded fiscal-year averages",
         "explained" if ROUNDING else True, f"FY{min(asst)}–FY{max(asst)}" + (f"; rounding gaps in {len(ROUNDING)} rows: " + "; ".join(ROUNDING) if ROUNDING else "")],
        ["editions", "values printed in several editions agree", not revisions or "explained",
         f"{len(revisions)} revised values; newest edition used" if revisions else "all agree"],
    ]
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [{"fiscal_year": y, "area_jp": "仙台市", **v, "source_edition": ed} for y, (v, ed) in sorted(cert.items())]
    rows += [{"fiscal_year": y, "area_jp": w, **v, "source_edition": ed} for y, (ws, ed) in sorted(cert_w.items()) for w, v in ws.items()]
    pd.DataFrame(rows).to_csv(OUT / "care_certified.csv", index=False)
    pd.DataFrame([{"fiscal_year": k[0], "group": k[1], "service": k[2], "benefits_k_yen": v, "source_edition": ed}
                  for k, (v, ed) in sorted(ben.items())]).to_csv(OUT / "care_benefits.csv", index=False)
    rows = [{"fiscal_year": y, "area_jp": "仙台市", **v, "source_edition": ed} for y, (v, ed) in sorted(asst.items())]
    rows += [{"fiscal_year": y, "area_jp": w, **v, "source_edition": ed} for y, (ws, ed) in sorted(asst_w.items()) for w, v in ws.items()]
    pd.DataFrame(rows).to_csv(OUT / "assistance.csv", index=False)
    with open(OUT / "revisions.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["table", "fiscal_year", "key", "old_value", "old_edition", "new_value", "new_edition"])
        w.writerows(revisions)
    with open(OUT / "checks.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["source", "check", "passed", "detail"])
        w.writerows(checks)
    print(f"ok: certified FY{min(cert)}–{max(cert)}, benefits FY{min(k[0] for k in ben)}–{max(k[0] for k in ben)}, "
          f"assistance FY{min(asst)}–{max(asst)}; {len(revisions)} revisions")
    return 0


if __name__ == "__main__":
    sys.exit(main())
