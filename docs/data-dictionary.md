# Data dictionary

**Tourism** files are in `data/processed/`; **population** files in `data/processed/population/` (see the end of this page).

All files in `data/processed/` are produced by `scripts/extract.py` from the City of Sendai 「仙台市観光統計基礎データ」 PDFs (editions H23–R7, covering 2007–2025), except longrun.csv (scripts/longrun.py) and excel_crosscheck.csv (scripts/crosscheck_excel.py). Values are counts of people unless noted.

## annual.csv
| Field | Meaning | Source table | Notes |
|---|---|---|---|
| year | Calendar year | – | 2007–2025 |
| visitors | 観光客入込数 (tourist visits, whole city) | §1 | Counts visits, not unique people |
| overnight_stays | 宿泊者数 (overnight guests, whole city) | §2 計 | Excludes 民泊 (private lodging) |
| foreign_stays | 外国人宿泊者数 | §3 国別 総計 | Actual figures only, estimates excluded |

## stays_by_district.csv
| Field | Meaning |
|---|---|
| year | Calendar year |
| district_jp / district_en | 旧仙台地区, 泉地区, 秋保地区, 宮城地区 (宮城地区 includes the 作並 hot-spring area) |
| stays | Overnight guests in that district |

Check: the four districts add up to the published 計 for every year. The 2014 and 2015 editions print only the city total; their district figures come from later editions.

## foreign_by_country.csv
| Field | Meaning |
|---|---|
| year | 2006–2025 |
| country_jp / country_en | 13 categories as printed, e.g. 中国（台湾・香港除く）, ヨーロッパ, その他・不明 |
| stays | Foreign overnight guests from that country or region |

Checks: categories add up to 総計, and 総計 equals the §3 仙台市 total in the same report.
Caveat: その他・不明 is large in some years (27% in 2019, 9% in 2025), so compare shares with it excluded.

## origin_share.csv
| Field | Meaning |
|---|---|
| year | 2010–2025 (each report gives its last two years) |
| origin_jp / origin_en | Where guests live: 宮城県内, 北海道, 東北地方, 関東地方, 北陸・中部, 近畿, 中国・四国, 九州・沖縄, 外国人 |
| share_pct | Share of guests in %, unknown excluded |

Check: shares add up to 100 (±0.3 for rounding).

## revisions.csv
Every value where a newer report changed a figure published in an older one (table, key, old value and report, new value and report). The newest report is used. Currently empty: all overlapping years agree.

## quality_flags.csv
Every printed 前年比 (year-on-year %) that doesn't match the ratio of the printed counts (report, table, year, printed %, calculated %). These are typos in the source; the counts are used as published. Currently five: R7 visitors 2024 (131.3% printed, 103.8% calculated), and four district values in H28 for 2014 printed as ratios (e.g. 0.9) instead of percentages (92.6).

## longrun.csv
| Field | Meaning |
|---|---|
| year | 1982–2025 |
| visitors / overnight_stays | City totals from the city's trend workbooks (irikomi.xlsx, syukuhaku.xlsx) |
| note | The city's own note for that year (events, the earthquake, COVID) |
| method_break | Set in 1996 and 2010, when the counting method changed |

Check: equals annual.csv for every overlapping year (2007–2025), or the run fails.

## excel_crosscheck.csv
For each report: how many of the values extracted from its PDF for its own year were found in the city's Excel version (values_found / values_checked). Any missing value fails the run. Currently 292 of 292.

---

# Population (`data/processed/population/`, from `scripts/population_extract.py`)

Areas: 仙台市 (city), the five wards (青葉区, 宮城野区, 若林区, 太白区, 泉区), and two sub-areas, 宮城総合支所 (part of 青葉区) and 秋保総合支所 (part of 太白区). Sub-areas are never added to the city total. Every file has `area_jp` and `area_en`.

## pop_monthly.csv
| Field | Meaning |
|---|---|
| date | 1st of the month, 1999-01-01 to latest |
| population, men, women | 推計人口: the census figure carried forward with monthly registry changes; re-based on each census (October 2005, 2010, 2015, 2020, 2025) |
| households | Reference only: households are defined differently in the census and the registry |

Checks: every file yields the city and all 5 wards; total = men + women; wards add up to the city; no month missing or duplicated.

## vitals_monthly.csv
| Field | Meaning |
|---|---|
| month | The month the births and deaths happened (each file reports the previous month) |
| births, deaths | Japanese + foreign residents where the file reports both (foreign residents from 2010) |

Checks: wards add up to the city for births and for deaths; summed per year they equal the yearly table printed in the newest file (2021–2025).

## age_groups.csv / age3.csv
| Field | Meaning |
|---|---|
| date | 2003-04-01 to latest, 2–3 dates a year |
| age_group | 0~4 … 95~99, 100歳以上 (age_groups.csv) |
| total, age_0_14, age_15_64, age_65_plus | age3.csv, derived from the 5-year groups |

Source: the resident registry (住民基本台帳), so totals differ slightly from 推計人口. Foreign residents included from July 2012. City and wards only (no sub-areas). Checks: groups add up to each total; wards add up to the city.

## projection.csv
| Field | Meaning |
|---|---|
| year | 2020 (census) to 2070 |
| total, age_0_14, age_15_64, age_65_plus | The city's projection (令和4年推計). Age groups are summed from the single-year ages, not taken from the city's summary table (which has an error in 2022, see checks.csv) |
| kind | census (2020) or projection |

## checks.csv
Every check run on every file, with passed True/False and a detail. Rows with passed=False are errors found in the source: currently four (Miyagino's natural change in the January 2010 file; the same 2022 under-15 figure printed for three wards in the projection summary table).

---

# Mobility (`data/processed/mobility/`, from `scripts/mobility_extract.py`)

## transit_fy.csv
| Field | Meaning |
|---|---|
| fiscal_year | April–March; FY2024 = April 2024–March 2025. FY2006–latest |
| mode | bus (市営バス, including chartered) or subway (地下鉄, both lines) |
| passengers | 乗車人員 for the year, from the 仙台市統計書 table 「市営バス及び地下鉄」 |
| source_edition | The newest yearbook edition the value was taken from |

Check: passengers ÷ days in the fiscal year = the printed daily average (±1). Exceptions explained in checks.csv.

## jr_stations_fy.csv
| Field | Meaning |
|---|---|
| fiscal_year | FY2007–latest (earlier years use different definitions) |
| station | Every JR station in Sendai, 総数 (total, excluding Shinkansen), and 新幹線（仙台駅） (Shinkansen at Sendai Station, listed separately) |
| daily_boardings | Average daily boardings |

Check: stations add up to 総数 (FY2008 on; the FY2007 total includes unmanned stations, per the table's footnote).

## subway_stations_fy.csv
| Field | Meaning |
|---|---|
| fiscal_year, line, station | FY2007–latest, 南北線 / 東西線 (from December 2015), station; 仙台（乗換） = transfers at Sendai |
| boardings | Boardings for the year, from 交通局 「乗車人員一覧」 |

Check: stations (with transfers) add up to each line's 総数. Not directly comparable with transit_fy.csv, which uses the bureau's ridership figure.

## airport_cy.csv
| Field | Meaning |
|---|---|
| year | Calendar year, 2007–latest |
| domestic, international, total | Boarding + alighting passengers at Sendai Airport. International includes Japanese residents travelling abroad |

Source: 国土交通省 「空港管理状況調書」 暦年・年度別 (10-year workbooks). Checks: boarding + alighting (+ transit) = subtotal; domestic + international = total; overlapping years compared across workbooks.

## revisions.csv / checks.csv
As for population: every value a newer edition changed, and every check with passed True / False / "explained" plus the reason.

---

# Disaster preparedness (`data/processed/disaster/`, from `scripts/disaster_extract.py`)

Source: 国土地理院 「指定緊急避難場所・指定避難所データ」 (出典：国土地理院), Sendai = municipality code 04100, downloaded by hand from https://hinanmap.gsi.go.jp/ after agreeing to the terms (`data/raw/disaster/GSI_TERMS.txt`). The 04000 files (all of Miyagi) are kept for a later comparison with other municipalities.

## sites.csv
| Field | Meaning |
|---|---|
| kind | shelter (指定避難所), shelter_welfare (指定避難所 for people arranged in advance), emergency_site (指定緊急避難場所) |
| id, name, address | GSI common ID, name and address as registered by the city |
| ward_jp / ward_en | Taken from the address; for the five expressway staircases with no ward in the address, from the ward boundaries (all 若林区). Every address ward is checked against the boundaries |
| lat, lon | Coordinates |
| flood … volcano | 1 if the emergency site is designated for that disaster type (empty for shelters) |
| ward_source | address, or boundary (the five expressway staircases, placed with the N03 ward polygons) |
| notes | 備考 for sites (e.g. 2階以上 = upper floors only) or the intake conditions for welfare shelters |

## ward_summary.csv
Per ward: population (latest October 1 推計人口), general and welfare shelters, emergency sites in total and per disaster type, and shelters / sites per 10,000 residents. There's no capacity field anywhere in the source.

---

# Land prices (`data/processed/landprice/`, from `scripts/landprice_extract.py`)

Source: 国土交通省 「国土数値情報 地価公示データ」 (L01) 2026, 2016 and 2006 editions for Miyagi, and 「行政区域データ」 (N03, 1 January 2025). Credit: 出典：国土交通省「国土数値情報」, CC BY 4.0. Downloaded by `scripts/landprice_download.py`. Prices are yen per m² as of 1 January.

## points.csv
| Field | Meaning |
|---|---|
| id | 標準地番号 as printed, e.g. 仙台青葉5-1 (5 = commercial; no digit = residential; 9 = industrial; 3 = land for future housing) |
| use_code / use_jp / use_en | 000 住宅地, 003 宅地見込地, 005 商業地, 009 工業地 |
| ward_jp / ward_en | From the municipality code; checked against the address and the ward polygon |
| address, current_use, area_desc | 所在地, 利用現況, 周辺の土地の利用現況 |
| station, station_m | Nearest station and the road distance in metres, as in the appraisal |
| zoning | 用途地域 |
| price_2026, yoy_pct | 2026 price and the printed year-on-year % |
| change_5y_pct, change_10y_pct | Change since 2021 / 2016; empty if the point wasn't surveyed then |
| first_year | First year the point has a price |
| lat, lon | Location |

## history.csv
id, year, price: every year 1983–2026 in which a 2026 point was surveyed (from the 2026 file's history columns).

## index.csv
| Field | Meaning |
|---|---|
| group | residential or commercial |
| ward_jp / ward_en | 仙台市 (city) or a ward (residential only) |
| index | Chained median index, 2011 = 100: each year, the median ratio of points priced in that year and the year before. Empty where fewer than 10 points compare |
| points_compared | Points priced in both that year and the year before |

## ward_summary.csv
Per ward (and 仙台市) and use: points, median 2026 price, median 1-, 5- and 10-year change, and how many points have a 5-year change.

## sendai_wards.geojson
The five ward polygons from N03, simplified (0.0003°, about 30 m) for the maps. Also used by the disaster page.

## checks.csv
As for the other themes. Currently 7 passed, 1 explained (the index rebuilt from the 2016 file's points differs by at most 1.2%: the 2026 file only holds surviving points), 0 source errors.

---

# Economy and jobs (`data/processed/economy/`, from `scripts/economy_extract.py`)

Source: 仙台市統計書, chapters 事業所, 工業, 商業, 市民経済計算 and 労働 (newest 15 editions, downloaded by `scripts/economy_download.py`). Tables are found by title. Each value comes from the newest edition that prints it.

## jobs_fy.csv / jobs_monthly.csv
| Field | Meaning |
|---|---|
| fiscal_year / month | FY2007–; months for each edition's latest fiscal year |
| active_applicants, active_openings | 月間有効求職者数 / 月間有効求人数 (fiscal year: sum of the 12 months) |
| new_applicants, new_openings | 新規求職申込件数 / 新規求人数 |
| placements, filled | 就職件数 / 充足数 |
| ratio_active, ratio_new | 有効求人倍率 (C/A) and 新規求人倍率 (D/B) |
| online_included | True from FY2021: applicants who registered online are counted |

Hello Work Sendai covers Sendai, Natori, Iwanuma, Watari and Yamamoto. General placements, new graduates excluded, part-time included. Checks: every printed ratio matches the counts; 12 months add up to the fiscal year.

## gdp_fy.csv
| Field | Meaning |
|---|---|
| fiscal_year | FY2016–2022 (newest edition only) |
| code, item_jp, level | Item number as printed (1.–20.; sub-items like 3.(5)), name, 1 = activity / total, 2 = sub-item |
| nominal_mn_yen, real_mn_yen | 経済活動別市内総生産, million yen; real is chain-linked (doesn't add up) |

Checks: activities 1–16 = 小計; 小計 + 輸入品に課される税 − 控除 = 市内総生産; sub-items add up; printed growth rates match. Older editions' totals are compared in revisions.csv (they differ by up to 3.8%) and not used.

## census.csv
Private establishments and employees by industry (大分類 A–R, plus A-R = 全産業) and area (仙台市 and the five wards), 経済センサス-活動調査 2012, 2016 and 2021. Public sector (S) excluded. Checks: wards = city; industries = 全産業; the same census is identical in every edition.

## manufacturing.csv
工業の推移, establishments with 4 or more employees, 1982–: establishments, workers, wages, materials, shipments and value added (万円). `shipments_method_break` marks 2007; `excludes_sole_proprietors` is True from 2020.

## commerce.csv
商業の推移, 1958–2021 (survey years): establishments, employees and annual sales (百万円) for total, wholesale and retail. Wholesale/retail breakdowns for the whole city start in 1966 (some years total only). 2016 and 2021 come from the economic census.

## revisions.csv / checks.csv
As for the other themes.

---

# City finances (`data/processed/finance/`, from `scripts/finance_extract.py`)

Source: 仙台市統計書, 財政 chapter, newest 15 editions (`python scripts/yearbook_download.py finance`). Settled amounts (決算額), nominal.

## settlements.csv
fiscal_year (1930–), revenue_total / revenue_general / revenue_special, spending_total / spending_general / spending_special, in **yen**. From the newest edition's 歳入歳出決算の推移. FY1987 includes the merged municipalities (泉市, 秋保町, 宮城町) for part of the year.

## revenue.csv / spending.csv
fiscal_year (2009–), item_jp (款, including 総額), settled_k_yen (thousand yen), source_edition. General account only.

## taxes.csv
fiscal_year, group (普通税 / 目的税 for level 2), tax_jp, level (0 = 総額, 1 = group, 2 = tax), assessed_k_yen (調定額), collected_k_yen (収入済額).

## debt.csv
fiscal_year, account (total, 一般会計, 特別会計, 企業会計), end / borrowed / repaid / start (thousand yen). The city total runs from FY2006; the account split from FY2010 (each edition gives it for its latest year).

## debt_purpose.csv
Newest year only: account, group (普通債 / 災害復旧債 / その他, general account), purpose, end / borrowed / repaid / start.

## revisions.csv / checks.csv
As for the other themes. One source issue: general-account debt doesn't reconcile from FY2020 (see the page's caveats).

---

# Fiscal health (`data/processed/fiscal_health/`, from `scripts/fiscal_health_extract.py`)

Source: 総務省「地方公共団体の主要財政指標一覧」, FY2005–2024 (`scripts/fiscal_health_download.py`; FY2003–04 are PDF only).

## indicators.csv
| Field | Meaning |
|---|---|
| fiscal_year | FY2005– |
| group | designated (the 20 designated cities), miyagi (all municipalities in Miyagi, Sendai included), average (総務省's 政令指定都市 and 全国市町村 averages) |
| pref, city | As printed (ヶ written as ケ) |
| indicator | 財政力指数, 経常収支比率, 実質公債費比率, 将来負担比率 (FY2007–), ラスパイレス指数, 起債制限比率 (FY2005–06) |
| value | As printed; empty with no_burden=True where the file prints '–' (no net future burden) |

## checks.csv
Per year: designated-city list as expected; printed 財政力指数 average = average of the cities (±0.01); Sendai's values identical in both files.

---

# Children and education (`data/processed/children/`, from `scripts/children_extract.py`)

Source: 仙台市統計書, chapters 社会福祉 and 教育・文化, newest 15 editions (`python scripts/yearbook_download.py children`).

## preschool.csv
kind (nursery 保育所 on 1 April; kindergarten 幼稚園 and kodomoen 幼保連携型認定こども園 on 1 May), year, facilities, children; nurseries also places and under3; kindergartens and centres also boys, girls.

## schools.csv
kind (elementary, junior_high, high_school, university), year (1 May), schools, pupils (students), boys, girls; elementary/junior high also classes; university also graduate (大学院).

## progression.csv
year (March graduates), graduates, men, women, to_university (大学等進学者), university_rate (calculated), rate_printed (where the yearbook prints it, 2020–).

## revisions.csv / checks.csv
As for the other themes. Currently no revisions; one source error (2017 edition, university table).

---

# Ageing and welfare (`data/processed/welfare/`, from `scripts/welfare_extract.py`)

Source: 仙台市統計書, 社会福祉 chapter (same download as children and education).

## care_certified.csv
fiscal_year (end of year), area_jp (仙台市; wards for each edition's latest year), 総数 and 要支援1–2 / 要介護1–5. Includes the few people aged 40–64 (第2号被保険者).

## care_benefits.csv
fiscal_year, group (total, 居宅介護サービス, 地域密着型サービス, 施設サービス), service (empty = group total), benefits_k_yen (thousand yen; insurance payments, user co-payments excluded).

## assistance.csv
fiscal_year (average of monthly counts), area_jp, households and by type (高齢者世帯, 母子世帯, 傷病・障害者世帯, その他の世帯), persons, rate_per_1000.

## revisions.csv / checks.csv
As for the other themes.
