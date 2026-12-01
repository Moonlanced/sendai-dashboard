"""Children and education in Sendai, from the 社会福祉 and 教育・文化 chapters of the 仙台市統計書.

Input:  data/raw/children/<edition>/{社会福祉,教育・文化}/*.xls[x]   (python scripts/yearbook_download.py children)
Each table prints five years; 15 editions give FY2006– for most tables. Tables are found by title.
Reading helpers are shared with economy_extract.py.

Output: data/processed/children/
  preschool.csv     nurseries (保育所: places, children, of which under 3), kindergartens (幼稚園) and
                    certified centres (幼保連携型認定こども園): facilities and children
  schools.csv       elementary, junior high, high school, university: schools, classes, pupils / students
  progression.csv   high-school graduates (March) and the share going on to university or junior college
  revisions.csv     every value a newer edition changed (values marked "r" in the source are revisions)
  checks.csv        every check and its result

Hard checks (non-zero exit):
  * a table can't be found in the newest edition, or a year row can't be read
  * pupils: total = boys + girls, for every school type and year
  * high-school graduates: total = men + women; university-bound ÷ graduates matches the printed rate (±0.05)
  * nurseries: municipal + private = the latest year's total (facilities, places, children)
  * graduates by ward add up to the city for the latest year
"""
from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

import pandas as pd

from economy_extract import CheckError, edition_year, find, load_edition, norm

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "children"
OUT = ROOT / "data" / "processed" / "children"
ERA = {"平成": 1988, "令和": 2018}
WARDS = ["青葉区", "宮城野区", "若林区", "太白区", "泉区"]

# table: (title regex, header keyword marking the first data column, {field: position among the numbers},
#         [(total, part, part)] sums to check, required in the newest edition)
TABLES = {
    "kindergarten": (r"幼稚園の園数", ("園数", "幼稚園数"), {"facilities": 0, "children": 3, "boys": 4, "girls": 5}, [("children", "boys", "girls")], True),
    "kodomoen": (r"幼保連携型認定こども園の園数", "園数", {"facilities": 0, "children": 3, "boys": 4, "girls": 5},
                 [("children", "boys", "girls")], True),
    "nursery": (r"保育所の概況", "施設数", {"facilities": 0, "places": 1, "children": 2, "under3": 3}, [], True),
    "elementary": (r"小学校の学校数", "学校数", {"schools": 0, "classes": 1, "pupils": 2, "boys": 3, "girls": 4},
                   [("pupils", "boys", "girls")], True),
    "junior_high": (r"\d+\.中学校の学校数", "学校数", {"schools": 0, "classes": 1, "pupils": 2, "boys": 3, "girls": 4},
                    [("pupils", "boys", "girls")], True),
    "high_school": (r"高等学校の学校数", "学校数", {"schools": 0, "pupils": 1, "boys": 2, "girls": 3}, [("pupils", "boys", "girls")], True),
    "university": (r"\d+\.大学の学校数", "学校数", {"schools": 0, "pupils": 1, "boys": 2, "girls": 3, "graduate": 4},
                   [("pupils", "boys", "girls")], True),
    "hs_graduates": (r"進路別高等学校卒業者数", "合計", {"graduates": 0, "men": 1, "women": 2, "to_university": 3},
                     [("graduates", "men", "women")], True),
}


def clean(v) -> float | None:
    """'r10,554' (revised), '125(1)' (branch schools), '35［1］', '1.0000000000000002' → numbers; '-', '…' → None."""
    if isinstance(v, (int, float)):
        return float(round(v, 6))
    s = norm(v)
    s = re.sub(r"^r", "", s)
    s = re.sub(r"[（(\[［].*?[)）\]］]", "", s).replace(",", "")
    if re.fullmatch(r"-?\d+(\.\d+)?", s):
        return float(s)
    return None


def year_rows(where: str, rows: list[list], keyword: str | tuple[str, ...]):
    """[(year, [numbers from the first data column on])] and {ward: numbers} for the ward rows."""
    keys = (keyword,) if isinstance(keyword, str) else keyword
    # a short header cell: notes like 「学校数・教員数・職員数は…」 also start with the keyword
    head = next(((i, j) for i, r in enumerate(rows[:20]) for j, v in enumerate(r)
                 if any(norm(v).startswith(k) and len(norm(v)) <= len(k) + 3 for k in keys)), None)
    if head is None:
        raise CheckError(f"{where}: no '{keyword}' header")
    k = head[1]
    out, wards, era = [], {}, None
    for r in rows[head[0] + 1:]:
        label = "".join(norm(v) for v in r[:k])
        nums = [clean(v) for v in r[k:]]
        if not label or nums[:1] == [None] and not any(n is not None for n in nums):
            continue
        if label in WARDS:
            wards[label] = nums
            continue
        if m := re.fullmatch(r"(平成|令和)(\d+|元)年度?", label):
            era = m.group(1)
            y = ERA[era] + (1 if m.group(2) == "元" else int(m.group(2)))
        elif era and re.fullmatch(r"\d+", label):
            y = ERA[era] + int(label)
            if era == "平成" and y > 2019:
                raise CheckError(f"{where}: year {label} after 平成 ended")
        elif re.fullmatch(r".+(立|制)", label):  # 市立 / 私立 / 公立 / 全日制 / 定時制 breakdowns of the latest year
            wards[label] = nums
            continue
        elif label.startswith(("資料", "(", "（")):
            continue
        else:
            raise CheckError(f"{where}: can't read the row label {label!r}")
        if nums[0] is None:
            raise CheckError(f"{where} {y}: first value missing")
        out.append((y, nums))
    if not out:
        raise CheckError(f"{where}: no year rows")
    return out, wards


def main() -> int:
    editions = sorted((p for p in RAW.iterdir() if p.is_dir() and re.match(r"(平成|令和)", p.name)),
                      key=lambda p: edition_year(p.name)) if RAW.exists() else []
    if not editions:
        print("CHILDREN EXTRACTION FAILED: no editions — run scripts/yearbook_download.py children", file=sys.stderr)
        return 1
    newest = editions[-1]
    data: dict[str, dict[int, tuple[dict, str]]] = {t: {} for t in TABLES}
    checks, revisions, bad_tables = [], [], []
    try:
        tables = {e.name: load_edition(e) for e in editions}
        for e in editions:
            for name, (pattern, keyword, fields, sums, required) in TABLES.items():
                hits = find(tables[e.name], pattern, 6)
                if not hits:
                    if e == newest and required:
                        raise CheckError(f"{e.name}: no table matching {pattern}")
                    continue
                where, rows = hits[0]
                yrs, extra = year_rows(where, rows, keyword)
                # two different years with an identical row = a copy-paste error in that edition: don't use it
                dup = [(a[0], b[0]) for i, a in enumerate(yrs) for b in yrs[i + 1:] if a[1] == b[1]]
                if dup:
                    bad_tables.append([where, f"years {dup} have identical rows: rows shifted or copied in this edition",
                                       False, "this edition's table is not used; the other editions cover the same years"])
                    continue
                for y, nums in yrs:
                    rec = {f: nums[i] for f, i in fields.items()}
                    for tot, a, b in sums:
                        if None in (rec[tot], rec[a], rec[b]) or abs(rec[tot] - rec[a] - rec[b]) > 0.5:
                            raise CheckError(f"{where} {y}: {tot} {rec[tot]} ≠ {a} {rec[a]} + {b} {rec[b]}")
                    old = data[name].get(y)
                    if old:
                        for f in rec:
                            if old[0][f] != rec[f]:
                                revisions.append([name, y, f, old[0][f], old[1], rec[f], e.name])
                    data[name][y] = (rec, e.name)
                if name == "nursery" and {"市立", "私立"} <= set(extra):
                    last = yrs[-1][1]
                    for i, f in enumerate(["facilities", "places", "children"]):
                        if extra["市立"][i] + extra["私立"][i] != last[i]:
                            raise CheckError(f"{where}: municipal + private {f} ≠ total for {yrs[-1][0]}")
                if name == "hs_graduates":
                    if set(WARDS) <= set(extra):
                        for i in range(4):
                            if sum(extra[w][i] for w in WARDS) != yrs[-1][1][i]:
                                raise CheckError(f"{where}: wards don't add up to the city for {yrs[-1][0]}")
                    # the printed university rate sits in the continuation sheet of the same table
                    cont = [h for h in find(tables[e.name], r"大学等進学率", 6) if h[0].rsplit("#", 1)[0] == where.rsplit("#", 1)[0]]
                    if cont:
                        cw, crows = cont[0]
                        col = next(j for r in crows[:8] for j, v in enumerate(r) if "大学等進学率" in norm(v))
                        cy, _ = year_rows(cw, crows, "(c)")
                        offset = next(j for r in crows[:12] for j, v in enumerate(r) if norm(v).startswith("(c)"))
                        for y, nums in cy:
                            # the rate sits under its header, sometimes one or two merged cells to the right
                            printed = next((n for n in nums[col - offset:col - offset + 3] if n is not None), None)
                            rec = data[name][y][0]
                            calc = rec["to_university"] / rec["graduates"] * 100
                            if printed is None or abs(printed - calc) > 0.051:
                                raise CheckError(f"{cw} {y}: printed 大学等進学率 {printed}, calculated {calc:.2f}")
                            data[name][y][0]["rate_printed"] = printed
        for name in TABLES:
            if data[name]:
                ys = sorted(data[name])
                gaps = sorted(set(range(ys[0], ys[-1] + 1)) - set(ys))
                checks.append([name, "totals = boys + girls (where printed) every year, every edition", True,
                               f"{ys[0]}–{ys[-1]}" + (f"; missing years {gaps}" if gaps else "")])
        checks += bad_tables
        checks.append(["nursery", "municipal + private = total (facilities, places, children), latest year of each edition", True, ""])
        checks.append(["hs_graduates", "wards add up to the city; university-bound ÷ graduates = printed 大学等進学率 (±0.05)", True,
                       f"{sum(1 for r in data['hs_graduates'].values() if 'rate_printed' in r[0])} years with a printed rate"])
    except (CheckError, KeyError, IndexError, StopIteration) as e:
        print(f"CHILDREN EXTRACTION FAILED: {type(e).__name__}: {e}", file=sys.stderr)
        return 1

    def frame(names):
        return pd.DataFrame([{"kind": n, "year": y, **rec, "source_edition": ed} for n in names for y, (rec, ed) in sorted(data[n].items())])

    OUT.mkdir(parents=True, exist_ok=True)
    frame(["nursery", "kindergarten", "kodomoen"]).to_csv(OUT / "preschool.csv", index=False)
    frame(["elementary", "junior_high", "high_school", "university"]).to_csv(OUT / "schools.csv", index=False)
    g = frame(["hs_graduates"]).drop(columns="kind")
    g["university_rate"] = (g.to_university / g.graduates * 100).round(1)
    g.to_csv(OUT / "progression.csv", index=False)
    if revisions:
        checks.append(["editions", "values printed in several editions agree", "explained",
                       f"{len(revisions)} revised values (the source marks revisions with 'r'); newest edition used"])
    with open(OUT / "revisions.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["table", "year", "field", "old_value", "old_edition", "new_value", "new_edition"])
        w.writerows(revisions)
    with open(OUT / "checks.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["source", "check", "passed", "detail"])
        w.writerows(checks)
    print(f"ok: {', '.join(f'{n} {min(d)}–{max(d)}' for n, d in data.items() if d)}; {len(revisions)} revisions")
    return 0


if __name__ == "__main__":
    sys.exit(main())
