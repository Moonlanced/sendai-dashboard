# 仙台市 都市ダッシュボード / Sendai City Dashboard

**仙台市が年ごと・月ごとにバラバラに公開している統計を集め、相互に検証し、意思決定に使える形で可視化する。**
Collecting the statistics the City of Sendai publishes file by file, checking them against each other, and turning them into a dashboard a decision-maker can use.

**▶ Live dashboard:** (ここにStreamlitのURL / your Streamlit URL here)

![Population page](docs/screenshot_population_ja.png)

## ページ / Pages

| ページ / Page | 問い / Question | データ / Data |
|---|---|---|
| 👥 人口 / Population | どの区で人口減少・高齢化が進み、2070年までにどう変わるか / Which wards are shrinking and ageing, and how does that change by 2070? | 推計人口 335か月分（1999–）、年齢別人口（2003–）、将来人口推計（–2070） |
| 🚇 交通 / Mobility | コロナ後、市民の移動と空の玄関口はどこまで戻ったか / How far have travel in the city and through the airport come back since COVID? | 市営バス・地下鉄（2006年度–）、JR各駅・地下鉄駅別（2007年度–）、仙台空港（2007–） |
| 🛟 防災 / Disaster preparedness | 災害の種類ごとに、どこへ避難できるか。津波に対応した場所はどこにあるか / Where can people go for each kind of disaster, and where are the tsunami sites? | 指定避難所231・指定緊急避難場所314（国土地理院） |
| 🏘️ 地価 / Land prices | どこの地価が上がり、どこが止まっているか / Where are land prices rising, and where have they stalled? | 地価公示 306地点（1983–2026）、区の境界（国土数値情報） |
| 💼 経済・雇用 / Economy and jobs | 仙台は何で稼ぎ、仕事はどこにあるか / What does Sendai earn from, and where is the work? | 求人倍率（2007年度–）、市内総生産、経済センサス、卸売・製造業の長期推移（統計書14版） |
| 🏛️ 市の財政 / City finances | お金はどこから来て、どこへ行くか / Where does the money come from and where does it go? | 決算の推移（1930年度–）、歳入・歳出、市税、市債（統計書15版） |
| ⚖️ 財政の健全性 / Fiscal health | 仙台は他の政令市と比べてどうか / How does Sendai compare with the other designated cities? | 総務省「主要財政指標」2005–2024年度、政令市20市・県内35市町村 |
| 🎒 子ども・教育 / Children and education | 少子化に仙台はどう対応しているか / How is Sendai adapting to fewer births? | 出生数、保育所・こども園・幼稚園、学校、大学（統計書15版） |
| 🤝 高齢化と福祉 / Ageing and welfare | 介護と生活保護はどう変わったか / How have long-term care and public assistance changed? | 要介護認定者・介護保険給付（2008年度–）、生活保護（2006年度–）、高齢者人口の推計 |
| 🧳 観光 / Tourism | コロナ前からどこまで回復し、インバウンドの構成はどう変わったか / How far has tourism recovered, and how has the mix of foreign visitors changed? | 観光統計 15冊（2007–）、長期推移（1982–） |

## 課題 / Problem
市の統計は1か月・1年ごとに別々のファイル（PDF・Excel）で公開されています。各ファイルは直近の数値しか載せておらず、年によって表のレイアウトも異なります。長期の推移や区ごとの比較を見るには、数百のファイルをつなぎ合わせ、ファイル間の食い違いを確認する必要があります。

The city publishes each month or year as a separate file, each covering only recent figures, with layouts that change over the years. Seeing long-run trends or comparing wards means stitching hundreds of files together and checking them against each other.

**想定ユーザー:** 市の企画担当者。人口や観光の変化を、根拠のある数字で説明したい。
**Persona:** a city planner who has to explain changes in population and tourism with numbers that hold up.

## 主な結果 / Key findings

**人口 / Population** ([全文 / full](docs/insights_population.md))
- 人口は2022年11月がピーク（1,099,547人）。2017年から自然減で、出生は1999年比 **−37%** / Population peaked in Nov 2022; deaths have outnumbered births since 2017, and births are down 37% since 1999.
- 泉区は2003年に最も若い区（65歳以上12.0%）→ 現在は最も高齢（30.2%）。2070年には人口が2020年の **52%** の見込み / Izumi went from youngest to oldest ward and is projected to shrink to 52% of its 2020 size by 2070.

**交通 / Mobility** ([全文 / full](docs/insights_mobility.md))
- 地下鉄は2024年度に過去最多（2019年度比102%）、市営バスはコロナ前から長期減少（2014年度比77%）/ The subway set a record in FY2024; city buses are at 77% of FY2014.
- 仙台空港は2025年に過去最多の397万人、国際線は2019年比 **160%** / Sendai Airport had its busiest year in 2025; international passengers are at 160% of 2019.

**防災 / Disaster preparedness** ([全文 / full](docs/insights_disaster.md))
- 津波に対応した避難場所82か所は宮城野区・若林区に集中し、62か所は上階・屋上への垂直避難 / The 82 tsunami sites are concentrated in Miyagino and Wakabayashi; 62 mean going to upper floors or a roof.
- 人口あたりの避難所は泉区が最多、若林区が最少 / Izumi has the most shelters per resident, Wakabayashi the fewest.

**地価 / Land prices** ([全文 / full](docs/insights_landprice.md))
- 2012年を底に14年連続上昇。住宅地は1991年ピークの13%下まで戻り、商業地はピークの約34% / Rising for 14 years since 2012: residential is 13% below its 1991 peak, commercial at about 34% of its peak.
- 人口が減った泉区・宮城野区でも住宅地は5年で34〜36%上昇。下落は泉区の3地点のみ / Residential land rose 34–36% in five years even in the wards losing population; only three points (all in Izumi) fell in 2026.

**経済・雇用 / Economy and jobs** ([全文 / full](docs/insights_economy.md))
- 市内総生産の最大は卸売・小売（20.9%）、製造業は4.4%。建設業は2016年度から実質−45% / Wholesale and retail is 20.9% of city GDP, manufacturing 4.4%; construction is down 45% in real terms since FY2016.
- 従業者の43%が青葉区。医療・福祉は2012年から+36%。卸売販売額は1991年のピークから−32% / 43% of jobs are in Aoba; health and welfare employment is up 36% since 2012; wholesale sales are 32% below their 1991 peak.

**市の財政 / City finances** ([全文 / full](docs/insights_finance.md))
- 健康福祉費は歳出の28%（2009年度）→40%（2024年度）。市税は歳入の37% / Health and welfare rose from 28% to 40% of spending; city tax is 37% of revenue.
- 市債残高は2015年度末の1.39兆円がピークで1.26兆円に。一般会計の残高の32%は臨時財政対策債 / Debt peaked at ¥1.39 trillion (FY2015), now ¥1.26 trillion; 32% of general-account debt is 臨時財政対策債.

**財政の健全性 / Fiscal health** ([全文 / full](docs/insights_fiscal_health.md))
- 将来負担比率は169.8%（2008年度）→44.6%（2024年度）で政令市平均以下。一方、経常収支比率は98.8%と高い / The future burden ratio fell from 169.8% to 44.6%, below the designated-city average, but the current balance ratio is high at 98.8%.

**子ども・教育 / Children and education** ([全文 / full](docs/insights_children.md))
- 出生数は2013年から−35%、幼稚園児は2007年から−48%。大学生は50,234人で2007年以降最多 / Births −35% since 2013, kindergarten enrolment −48% since 2007; 50,234 university students, the most since 2007.

**高齢化と福祉 / Ageing and welfare** ([全文 / full](docs/insights_welfare.md))
- 要介護認定者は2008年度から+73%、介護保険の給付は+91%。生活保護世帯は2006年度から倍増し、46%が高齢者世帯 / Care certification +73% and benefits +91% since FY2008; households on assistance doubled since FY2006, 46% of them elderly.

**観光 / Tourism** ([全文 / full](docs/insights.md))
- 2025年は入込数・宿泊者数とも **1982年以降の最高値**。外国人宿泊者数は2019年比 **229%** / 2025 is the highest year since 1982; foreign guests are at 229% of 2019.
- 作並を含む宮城地区の宿泊者はコロナ前から長期減少（2007年30.4万→2025年15.2万）/ Stays in the Sakunami area have been falling since long before COVID.

## アプローチ / Approach
1. **収集 / Collect:** 市の索引ページを読み、リンクされたファイルをすべて取得（ファイル名の不規則さに依存しない）/ Read the city's own index pages and fetch every linked file, so irregular file names don't matter.
2. **抽出 / Extract:** 列は位置ではなく構造で特定（総数＝男＋女、自然増加数＝出生−死亡）。レイアウトが変わっても読める / Columns are found by structure, not position (total = men + women; natural change = births − deaths), so layout changes don't break the parser.
3. **検証 / Validate:** 合計値・ファイル間・Excel版・市の年次表と照合。食い違いがあれば処理を停止。原資料の誤記は修正せず記録 / Every figure is checked against published totals, other files, the Excel versions and the city's yearly tables. Any mismatch stops the run; errors in the source are logged, never silently fixed.
4. **可視化 / Visualise:** Streamlit、日英切り替え / Streamlit, Japanese and English.
5. **自動更新 / Automate:** GitHub Actionsで毎月再取得・再検証 / Re-fetched and re-checked monthly by GitHub Actions.

## 品質 / Data quality
- 観光：15冊の報告書・Excel版（292項目）・長期推移表（重複19年）がすべて一致 / Tourism: 15 reports, their Excel versions (292 values) and the long-run series all agree.
- 人口：335か月すべてで区の合計＝市、総数＝男＋女。月別出生・死亡の年合計が市の年次表と完全一致 / Population: every month checked; yearly births and deaths match the city's own table exactly.
- 交通：372件の検証で説明のつかない不一致0件。15冊の統計書の重複年を照合し、改訂1件を記録 / Mobility: 372 checks, none unexplained; overlapping years compared across 15 yearbook editions, one revision logged.
- 地価：2016年版・2006年版で公表された価格と2026年版の過去価格5,306件が完全一致、全地点が区の境界・住所と一致 / Land prices: 5,306 prices published in 2016 and 2006 match the 2026 file exactly; every point matches its ward boundary and address.
- 経済：求人倍率と件数が全行で一致、市内総生産・センサスの合計がすべて一致 / Economy: job ratios match counts in every row; GDP and census totals all add up.
- 財政：1930年度以降の全年度で会計の合計が一致、歳入・歳出・市税を表どうしで照合 / Finance: account totals match for every year since 1930; revenue, spending and city tax cross-checked between tables.
- 原資料の誤記・不整合を **13件** 検出・記録（観光5件、人口4件、交通1件、経済1件、財政1件、教育1件）/ **13 errors** found in the source and logged (tourism 5, population 4, mobility 1, economy 1, finance 1, education 1).

詳細 / Details: [data dictionary](docs/data-dictionary.md) · [decisions](docs/decisions.md) · [roadmap](docs/roadmap.md) · [requirements](docs/requirements.md)

## 実行方法 / Run it
```bash
pip install -r requirements.txt

# 観光 / tourism
python scripts/download.py --all     # PDF・Excel・長期推移表
python scripts/extract.py
python scripts/longrun.py
python scripts/crosscheck_excel.py

# 人口 / population
python scripts/population_download.py   # 約400ファイル、5分程度 / ~400 files, about 5 minutes
python scripts/population_extract.py

# 交通 / mobility
python scripts/mobility_download.py     # 統計書15冊・交通局・国交省 / yearbook, transport bureau, ministry
python scripts/mobility_extract.py

# 地価・区の境界 / land prices and ward boundaries (国土数値情報)
python scripts/landprice_download.py
python scripts/landprice_extract.py

# 経済・雇用 / economy and jobs (統計書15版の5章 / 5 chapters of 15 yearbook editions)
python scripts/yearbook_download.py economy
python scripts/economy_extract.py

# 市の財政 / city finances
python scripts/yearbook_download.py finance
python scripts/finance_extract.py

# 財政の健全性 / fiscal health (総務省)
python scripts/fiscal_health_download.py
python scripts/fiscal_health_extract.py

# 子ども・教育 / children and education
python scripts/yearbook_download.py children
python scripts/children_extract.py
python scripts/welfare_extract.py   # same download (社会福祉)

# 防災 / disaster (CSVs downloaded by hand from hinanmap.gsi.go.jp after agreeing to GSI's terms; needs the boundaries above)
python scripts/disaster_extract.py

streamlit run app/dashboard.py
```

## 出典 / Sources
- 仙台市観光戦略課「仙台市観光統計基礎データ」（平成23年〜令和7年）、「観光客入込数・宿泊者数の推移」
  https://www.city.sendai.jp/kankokikaku/toukei/toukei.html
- 仙台市「推計人口」「住民基本台帳による区・年齢（5歳階級）別人口」「仙台市の将来人口推計（令和4年推計）」
  https://www.city.sendai.jp/chosatoke/shise/toke/index.html
- 仙台市統計書「交通・運輸・通信」（平成23年版〜令和7年版） https://www.city.sendai.jp/chosatoke/shise/toke/tokesho/index.html
- 仙台市交通局「乗車人員一覧」 https://www.kotsu.city.sendai.jp/subway/joushajinin/
- 国土交通省「空港管理状況調書」 https://www.mlit.go.jp/koku/15_bf_000185.html
- 出典：国土地理院「指定緊急避難場所・指定避難所データ」 https://www.gsi.go.jp/bousaichiri/hinanbasho.html （最新の状況は仙台市に確認のこと / check the City of Sendai for the current situation）
- 仙台市統計書「事業所」「工業」「商業」「市民経済計算」「労働」「財政」「社会福祉」「教育・文化」（平成23年版〜令和7年版）
- 総務省「地方公共団体の主要財政指標一覧」 https://www.soumu.go.jp/iken/shihyo_ichiran.html
- 出典：国土交通省「国土数値情報（地価公示データ・行政区域データ）」（CC BY 4.0） https://nlftp.mlit.go.jp/ksj/

いずれも作成者が加工して作成。将来推計は仙台市によるもの。 / All processed by the author; projections are the city's.
