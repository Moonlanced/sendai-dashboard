"""Sendai city dashboard (Streamlit, multi-page).

Run:  streamlit run app/dashboard.py
Each page lives in its own module and reads the CSVs its pipeline produces:
  tourism.py     <- scripts/extract.py, longrun.py, crosscheck_excel.py
  population.py  <- scripts/population_extract.py
  mobility.py    <- scripts/mobility_extract.py
  disaster.py    <- scripts/disaster_extract.py
  landprice.py   <- scripts/landprice_extract.py
  economy.py     <- scripts/economy_extract.py
  finance.py     <- scripts/finance_extract.py
  fiscal_health.py <- scripts/fiscal_health_extract.py
  children.py    <- scripts/children_extract.py
  welfare.py     <- scripts/welfare_extract.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
import children  # noqa: E402
import disaster  # noqa: E402
import economy  # noqa: E402
import finance  # noqa: E402
import fiscal_health  # noqa: E402
import landprice  # noqa: E402
import mobility  # noqa: E402
import population  # noqa: E402
import tourism  # noqa: E402
import welfare  # noqa: E402

TITLE = {"ja": "仙台市 都市ダッシュボード", "en": "Sendai City Dashboard"}
INTRO = {
    "ja": "仙台市が公開している統計を集め、検証し、問いに答える形で可視化しています。各ページの「データと注意点」に出典と検証内容を記載しています。",
    "en": "Statistics published by the City of Sendai, collected, checked against each other, and organised around the questions a city planner would ask. Every page lists its sources and checks under 'Data and caveats'.",
}
PAGES = {
    "home": {"ja": "ホーム", "en": "Home"},
    "population": {"ja": "人口", "en": "Population"},
    "mobility": {"ja": "交通", "en": "Mobility"},
    "disaster": {"ja": "防災", "en": "Disaster preparedness"},
    "landprice": {"ja": "地価", "en": "Land prices"},
    "economy": {"ja": "経済・雇用", "en": "Economy and jobs"},
    "finance": {"ja": "市の財政", "en": "City finances"},
    "fiscal_health": {"ja": "財政の健全性", "en": "Fiscal health"},
    "children": {"ja": "子ども・教育", "en": "Children and education"},
    "welfare": {"ja": "高齢化と福祉", "en": "Ageing and welfare"},
    "tourism": {"ja": "観光", "en": "Tourism"},
}


def home() -> None:
    lang = st.session_state.get("lang", "ja")
    st.title(TITLE[lang])
    st.write(INTRO[lang])
    pop = population.load()["pop_monthly"]
    city = pop[pop.area_jp == "仙台市"].set_index("date")["population"]
    tour = tourism.load()["annual"].set_index("year")
    y = tour.index.max()
    ap = mobility.load()["airport"].set_index("year")
    c = st.columns(4)
    c[0].metric({"ja": "人口", "en": "Population"}[lang] + f" ({city.index[-1]:%Y-%m})", f"{city.iloc[-1]:,.0f}",
                f"{city.iloc[-1] - city.max():+,.0f} " + {"ja": "（ピーク比）", "en": "vs peak"}[lang], delta_color="off")
    c[1].metric({"ja": "観光客入込数", "en": "Tourist visits"}[lang] + f" ({y})", f"{tour.loc[y, 'visitors']:,.0f}")
    c[3].metric({"ja": "仙台空港 旅客数", "en": "Sendai Airport passengers"}[lang] + f" ({ap.index.max()})",
                f"{ap.total.iloc[-1]:,.0f}", f"{ap.total.iloc[-1] / ap.total.loc[2019] * 100:.0f}% " + {"ja": "2019年比", "en": "of 2019"}[lang],
                delta_color="off")
    c[2].metric({"ja": "外国人宿泊者数", "en": "Foreign overnight stays"}[lang] + f" ({y})", f"{tour.loc[y, 'foreign_stays']:,.0f}",
                f"{tour.loc[y, 'foreign_stays'] / tour.loc[2019, 'foreign_stays'] * 100:.0f}% " + {"ja": "2019年比", "en": "of 2019"}[lang],
                delta_color="off")
    st.markdown(
        {"ja": "**ページ**\n- **人口**：どの区で人口減少・高齢化が進み、2070年までにどう変わるか\n- **交通**：コロナ後、市民の移動と空の玄関口はどこまで戻ったか\n- **防災**：災害の種類ごとに、どこへ避難できるか。津波に対応した場所はどこにあるか\n- **地価**：どこの地価が上がり、どこが止まっているか。住宅地と商業地、区、駅からの距離による違い\n- **経済・雇用**：仙台は何で稼ぎ、仕事はどこにあるか。求人倍率、市内総生産、産業別の従業者数\n- **市の財政**：お金はどこから来て、どこへ行くか。歳入・歳出、市税、市債残高\n- **財政の健全性**：仙台は他の政令市と比べてどうか。財政力指数、経常収支比率、実質公債費比率、将来負担比率\n- **子ども・教育**：少子化に仙台はどう対応しているか。出生数、保育所・こども園・幼稚園、学校、大学\n- **高齢化と福祉**：介護と生活保護はどう変わったか。要介護認定者、介護保険の給付、生活保護\n- **観光**：コロナ前からどこまで回復し、インバウンドの構成はどう変わったか",
         "en": "**Pages**\n- **Population**: which wards are shrinking and ageing, and how that changes by 2070\n- **Mobility**: how far travel in the city and through the airport has come back since COVID\n- **Disaster preparedness**: where people can go for each kind of disaster, and where the tsunami sites are\n- **Land prices**: where prices are rising and where they've stalled, by use, ward and distance to a station\n- **Economy and jobs**: what Sendai earns from and where the work is: jobs per applicant, city GDP, employees by industry\n- **City finances**: where the money comes from and where it goes: revenue, spending, city taxes, debt\n- **Fiscal health**: how Sendai compares with the other designated cities on the national fiscal indicators\n- **Children and education**: births, nurseries and kindergartens, schools and universities\n- **Ageing and welfare**: long-term care certification and benefits, and public assistance\n- **Tourism**: how far tourism has recovered, and how the mix of foreign visitors changed"}[lang])


def main() -> None:
    st.set_page_config(page_title="Sendai City Dashboard", page_icon="📊", layout="wide")
    choice = st.sidebar.radio("Language / 言語", ["日本語", "English"], horizontal=True)
    st.session_state["lang"] = lang = "ja" if choice == "日本語" else "en"
    nav = st.navigation([
        st.Page(home, title=PAGES["home"][lang], icon="🏠", default=True),
        st.Page(population.render, title=PAGES["population"][lang], icon="👥", url_path="population"),
        st.Page(mobility.render, title=PAGES["mobility"][lang], icon="🚇", url_path="mobility"),
        st.Page(disaster.render, title=PAGES["disaster"][lang], icon="🛟", url_path="disaster"),
        st.Page(landprice.render, title=PAGES["landprice"][lang], icon="🏘️", url_path="landprice"),
        st.Page(economy.render, title=PAGES["economy"][lang], icon="💼", url_path="economy"),
        st.Page(finance.render, title=PAGES["finance"][lang], icon="🏛️", url_path="finance"),
        st.Page(fiscal_health.render, title=PAGES["fiscal_health"][lang], icon="⚖️", url_path="fiscal-health"),
        st.Page(children.render, title=PAGES["children"][lang], icon="🎒", url_path="children"),
        st.Page(welfare.render, title=PAGES["welfare"][lang], icon="🤝", url_path="welfare"),
        st.Page(tourism.render, title=PAGES["tourism"][lang], icon="🧳", url_path="tourism"),
    ])
    nav.run()


main()
