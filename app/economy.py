"""Economy and jobs page of the Sendai city dashboard.

Data: data/processed/economy/*.csv, produced by scripts/economy_extract.py from the economy chapters
of the 仙台市統計書 (事業所, 工業, 商業, 市民経済計算, 労働).
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

DATA = Path(__file__).resolve().parent.parent / "data" / "processed" / "economy"
ACCENT, MUTED, WARN, BLUE = "#1f6f5c", "#9aa6a0", "#b4651e", "#3b6ea5"
WARDS = {"青葉区": "Aoba", "宮城野区": "Miyagino", "若林区": "Wakabayashi", "太白区": "Taihaku", "泉区": "Izumi"}

GDP_EN = {
    "農林水産業": "Agriculture, forestry, fishing", "鉱業": "Mining", "製造業": "Manufacturing",
    "電気・ガス・水道・廃棄物処理業": "Utilities, waste", "建設業": "Construction", "卸売・小売業": "Wholesale and retail",
    "運輸・郵便業": "Transport and post", "宿泊・飲食サービス業": "Hotels and restaurants", "情報通信業": "Information and communications",
    "金融・保険業": "Finance and insurance", "不動産業": "Real estate", "専門・科学技術、業務支援サービス業": "Professional and business services",
    "公務": "Public administration", "教育": "Education", "保健衛生・社会事業": "Health and social work", "その他のサービス": "Other services",
}
CENSUS_EN = {
    "A": "Agriculture, forestry", "B": "Fishing", "C": "Mining", "D": "Construction", "E": "Manufacturing", "F": "Utilities",
    "G": "Information and communications", "H": "Transport and post", "I": "Wholesale and retail", "J": "Finance and insurance",
    "K": "Real estate, rental", "L": "Professional and technical services", "M": "Hotels and restaurants",
    "N": "Personal services, leisure", "O": "Education", "P": "Health and welfare", "Q": "Compound services (post offices, co-ops)",
    "R": "Other services",
}

T = {
    "title": {"ja": "経済・雇用：仙台は何で稼ぎ、仕事はどこにあるか", "en": "Economy and jobs: what Sendai earns from, and where the work is"},
    "sub": {
        "ja": "ハローワーク仙台の求人倍率、市内総生産の産業構成、経済センサスの従業者数、卸売・製造業の長期推移",
        "en": "Jobs per applicant at Hello Work Sendai, the city's GDP by industry, employees by industry from the economic census, and the long-run trend in wholesale and manufacturing",
    },
    "k_ratio": {"ja": "有効求人倍率（{fy}年度）", "en": "Jobs per applicant (FY{fy})"},
    "k_gdp": {"ja": "市内総生産（{fy}年度）", "en": "City GDP (FY{fy})"},
    "k_emp": {"ja": "従業者数（{y}年）", "en": "Employees ({y})"},
    "k_whole": {"ja": "卸売・小売の割合", "en": "Wholesale & retail share"},
    "peak": {"ja": "ピーク {v:.2f}（{fy}年度）", "en": "peak {v:.2f} (FY{fy})"},
    "real_vs": {"ja": "実質 {v:+.1f}%（{fy}年度比）", "en": "real {v:+.1f}% vs FY{fy}"},
    "vs": {"ja": "{v:+.1f}%（{y}年比）", "en": "{v:+.1f}% vs {y}"},
    "q1": {"ja": "① 求人倍率の推移（ハローワーク仙台、月別）", "en": "① Jobs per applicant (Hello Work Sendai, monthly)"},
    "active": {"ja": "有効求人倍率", "en": "Active openings per applicant"},
    "new": {"ja": "新規求人倍率", "en": "New openings per new applicant"},
    "q1_note": {
        "ja": "有効求人倍率は2010年5月の{low:.2f}倍から、2018年12月に{high:.2f}倍まで上昇。コロナ禍で2020年度は{c:.2f}倍に低下し、その後{fy}年度は{last:.2f}倍。就職件数は2011年度の{p0:,.0f}件から{fy}年度は{p1:,.0f}件に減少。2021年度からはオンライン登録の求職者も含むため、前後の比較には注意。{gap}",
        "en": "Jobs per applicant rose from {low:.2f} in May 2010 to {high:.2f} in December 2018, fell to {c:.2f} in FY2020 (COVID) and stood at {last:.2f} in FY{fy}. Placements fell from {p0:,.0f} in FY2011 to {p1:,.0f} in FY{fy}. From FY2021, applicants registered online are included, so compare across that line with care.{gap}",
    },
    "gap_ja": "2022年度の月別値は令和5年版の取得待ち。",
    "gap_en": " Monthly figures for FY2022 are missing until the 2023 edition is downloaded.",
    "q2": {"ja": "② 市内総生産：何で稼いでいるか", "en": "② City GDP: what Sendai earns from"},
    "share": {"ja": "産業別の構成（{fy}年度、名目）", "en": "By industry (FY{fy}, nominal)"},
    "chg": {"ja": "{a}→{b}年度の変化（実質）", "en": "Change FY{a}→FY{b} (real)"},
    "q2_note": {
        "ja": "最大は卸売・小売業（{ws:.0f}%）で、専門・業務支援サービス、不動産、保健衛生・社会事業が続く。製造業は{mf:.0f}%と小さい（{fy}年度は石油・石炭製品の付加価値がマイナス）。建設業は{fy0}年度から実質{con:.0f}%と最も大きく減少（震災復興期の水準からの縮小）。",
        "en": "Wholesale and retail is the largest ({ws:.0f}%), followed by professional and business services, real estate, and health and social work. Manufacturing is small ({mf:.0f}%; in FY{fy} petroleum and coal products had negative value added). Construction fell most, down {con_abs:.0f}% in real terms since FY{fy0}, from the level of the post-earthquake reconstruction years.",
    },
    "q3": {"ja": "③ どこで何人が働いているか（経済センサス）", "en": "③ Who works where (economic census)"},
    "emp_chg": {"ja": "産業別の従業者数 2012→2021年", "en": "Employees by industry, 2012 → 2021"},
    "ward_mix": {"ja": "区別の従業者数（2021年）", "en": "Employees by ward (2021)"},
    "q3_note": {
        "ja": "従業者数は2012年から{g:+.1f}%。増加が最も大きいのは医療・福祉（{med:+,.0f}人、{medp:+.0f}%）。青葉区に市内の従業者の{aoba:.0f}%が集中し、情報通信業では{ict:.0f}%、金融・保険業では{fin:.0f}%が青葉区。",
        "en": "Employees are up {g:+.1f}% since 2012. Health and welfare grew most ({med:+,.0f}, {medp:+.0f}%). Aoba holds {aoba:.0f}% of the city's employees, {ict:.0f}% of those in information and communications and {fin:.0f}% of those in finance.",
    },
    "q4": {"ja": "④ 長期推移：卸売業と製造業", "en": "④ The long view: wholesale and manufacturing"},
    "whole": {"ja": "卸売業の年間販売額（兆円）", "en": "Wholesale sales (¥ trillion a year)"},
    "retail": {"ja": "小売業", "en": "Retail"},
    "wholesale": {"ja": "卸売業", "en": "Wholesale"},
    "manu": {"ja": "製造業の従業者数（4人以上の事業所）", "en": "Manufacturing workers (establishments with 4+ employees)"},
    "q4_note": {
        "ja": "卸売業の販売額は1991年の{w91:.1f}兆円がピークで、{wy}年は{wl:.1f}兆円（{wp:+.0f}%）。製造業の従業者は1991年の{m91:,.0f}人から{my}年は{ml:,.0f}人（{mp:+.0f}%）。点線は調査方法の変更。",
        "en": "Wholesale sales peaked at ¥{w91:.1f} trillion in 1991 and were ¥{wl:.1f} trillion in {wy} ({wp:+.0f}%). Manufacturing jobs fell from {m91:,.0f} in 1991 to {ml:,.0f} in {my} ({mp:+.0f}%). Dotted lines mark survey-method changes.",
    },
    "data": {"ja": "データと注意点", "en": "Data and caveats"},
}


def t(key: str, **kw) -> str:
    return T[key][st.session_state.get("lang", "ja")].format(**kw)


@st.cache_data
def load() -> dict[str, pd.DataFrame]:
    return {n: pd.read_csv(DATA / f"{n}.csv") for n in
            ["jobs_fy", "jobs_monthly", "gdp_fy", "census", "manufacturing", "commerce", "checks", "revisions"]}


def render() -> None:
    lang = st.session_state.get("lang", "ja")
    en = lang == "en"
    d = load()
    jf, jm, g, c, mf, cm = d["jobs_fy"], d["jobs_monthly"], d["gdp_fy"], d["census"], d["manufacturing"], d["commerce"]
    jm = jm.assign(date=pd.to_datetime(jm.month + "-01"))

    fy_last = int(jf.fiscal_year.max())
    peak = jf.loc[jf.ratio_active.idxmax()]
    top = g[g.level == 1]
    total = top[top.code == "20."].set_index("fiscal_year")
    fy_g, fy0 = int(top.fiscal_year.max()), int(top.fiscal_year.min())
    acts = top[top.code.str.fullmatch(r"([1-9]|1[0-6])\.")].copy()
    acts["label"] = acts.item_jp.map(GDP_EN) if en else acts.item_jp
    last = acts[acts.fiscal_year == fy_g].copy()
    sub = top[(top.code == "17.") & (top.fiscal_year == fy_g)].nominal_mn_yen.iloc[0]
    last["share"] = last.nominal_mn_yen / sub * 100
    city = c[c.area_jp == "仙台市"]
    yrs = sorted(city.year.unique())
    emp = city[city.industry_code == "A-R"].set_index("year").employees

    st.title(t("title"))
    st.caption(t("sub"))
    k = st.columns(4)
    k[0].metric(t("k_ratio", fy=fy_last), f"{jf.ratio_active.iloc[-1]:.2f}", t("peak", v=peak.ratio_active, fy=int(peak.fiscal_year)), delta_color="off")
    k[1].metric(t("k_gdp", fy=fy_g), f"¥{total.nominal_mn_yen[fy_g] / 1e6:.2f}" + ("兆" if not en else " tn"),
                t("real_vs", v=(total.real_mn_yen[fy_g] / total.real_mn_yen[2019] - 1) * 100, fy=2019), delta_color="off")
    k[2].metric(t("k_emp", y=yrs[-1]), f"{emp[yrs[-1]]:,.0f}", t("vs", v=(emp[yrs[-1]] / emp[yrs[0]] - 1) * 100, y=yrs[0]), delta_color="off")
    k[3].metric(t("k_whole"), f"{last[last.code == '6.'].share.iloc[0]:.0f}%", f"FY{fy_g}" if en else f"{fy_g}年度", delta_color="off")

    # ① jobs
    st.subheader(t("q1"))
    fig = go.Figure()
    for col, name, color in [("ratio_active", t("active"), ACCENT), ("ratio_new", t("new"), MUTED)]:
        s = jm.set_index("date")[col].asfreq("MS")  # gaps stay gaps
        fig.add_scatter(x=s.index, y=s.values, name=name, mode="lines", line=dict(color=color, width=2.5 if color == ACCENT else 1.5),
                        connectgaps=False, hovertemplate="%{x|%Y-%m}: %{y:.2f}<extra>" + name + "</extra>")
    fig.add_hline(y=1, line=dict(color="#5b6661", width=1, dash="dot"))
    for x, lab in [("2011-03-01", {"ja": "震災", "en": "Earthquake"}), ("2020-04-01", {"ja": "コロナ", "en": "COVID"}),
                   ("2021-04-01", {"ja": "オンライン求職者を含む", "en": "online applicants included"})]:
        fig.add_vline(x=x, line=dict(color=MUTED, dash="dot", width=1))
        fig.add_annotation(x=x, y=1, yref="paper", text=lab[lang], showarrow=False, xanchor="left", yanchor="top",
                           font=dict(size=11, color="#5b6661"), xshift=3)
    fig.update_layout(height=380, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.12), hovermode="x unified")
    st.plotly_chart(fig, use_container_width=True)
    low, high = jm.loc[jm.ratio_active.idxmin()], jm.loc[jm.ratio_active.idxmax()]
    jfi = jf.set_index("fiscal_year")
    missing = len(pd.period_range(jm.date.min(), jm.date.max(), freq="M")) > len(jm)
    st.caption(t("q1_note", low=low.ratio_active, high=high.ratio_active, c=jfi.ratio_active[2020], fy=fy_last,
                 last=jfi.ratio_active[fy_last], p0=jfi.placements[2011], p1=jfi.placements[fy_last],
                 gap=(T["gap_en"] if en else T["gap_ja"]) if missing else ""))

    # ② GDP
    st.subheader(t("q2"))
    a, b = st.columns(2)
    s = last.sort_values("share")
    fig = px.bar(s, x="share", y="label", orientation="h", text=s.share.map(lambda v: f"{v:.1f}%"),
                 title=t("share", fy=fy_g), labels={"share": "", "label": ""})
    fig.update_traces(marker_color=[WARN if x == "6." else ACCENT for x in s.code], textposition="outside", cliponaxis=False,
                      customdata=s.nominal_mn_yen / 1e5, hovertemplate="%{y}: %{x:.1f}% (¥%{customdata:,.0f}00m)<extra></extra>")
    fig.update_layout(height=520, margin=dict(l=10, r=40, t=40, b=10), title_font_size=14)
    a.plotly_chart(fig, use_container_width=True)
    first = acts[acts.fiscal_year == fy0].set_index("code").real_mn_yen
    ch = last.assign(chg=last.apply(lambda r: (r.real_mn_yen / first[r.code] - 1) * 100, axis=1)).sort_values("chg")
    ch = ch[ch.code != "2."]  # mining: a few hundred million yen, percentages meaningless
    fig = px.bar(ch, x="chg", y="label", orientation="h", text=ch.chg.map(lambda v: f"{v:+.0f}%"),
                 title=t("chg", a=fy0, b=fy_g), labels={"chg": "", "label": ""})
    fig.update_traces(marker_color=[WARN if v < 0 else ACCENT for v in ch.chg], textposition="outside", cliponaxis=False)
    fig.update_layout(height=520, margin=dict(l=10, r=40, t=40, b=10), title_font_size=14,
                      xaxis=dict(range=[ch.chg.min() * 1.35, max(ch.chg.max(), 0) * 1.35 + 5]))
    b.plotly_chart(fig, use_container_width=True)
    con = ch[ch.code == "5."].chg.iloc[0]
    st.caption(t("q2_note", ws=last[last.code == "6."].share.iloc[0], mf=last[last.code == "3."].share.iloc[0], fy=fy_g,
                 fy0=fy0, con=con, con_abs=abs(con)))

    # ③ census
    st.subheader(t("q3"))
    a, b = st.columns(2)
    inds = city[city.industry_code != "A-R"].pivot(index="industry_code", columns="year", values="employees")
    names = city[(city.industry_code != "A-R") & (city.year == yrs[-1])].set_index("industry_code").industry_jp
    inds["label"] = [CENSUS_EN[i] if en else names[i] for i in inds.index]
    inds = inds[inds[yrs[-1]] >= 3000].sort_values(yrs[-1])
    fig = go.Figure()
    for y, col in zip(yrs, ["#c9d8cf", "#7fb39c", ACCENT]):
        fig.add_bar(y=inds.label, x=inds[y], name=str(y), orientation="h", marker_color=col)
    fig.update_layout(barmode="group", height=620, margin=dict(l=10, r=10, t=40, b=10), legend=dict(orientation="h", y=-0.06),
                      title=dict(text=t("emp_chg"), font=dict(size=14)))
    a.plotly_chart(fig, use_container_width=True)
    w = c[(c.year == yrs[-1]) & (c.area_jp != "仙台市") & (c.industry_code.isin(["I", "P", "R", "M", "D", "H", "G", "E", "J"]))].copy()
    w["ward"] = w.area_jp.map(WARDS) if en else w.area_jp
    w["ind"] = w.industry_code.map(CENSUS_EN) if en else w.industry_jp
    fig = px.bar(w, x="ward", y="employees", color="ind", title=t("ward_mix"), labels={"ward": "", "employees": "", "ind": ""},
                 color_discrete_sequence=["#1f6f5c", "#3b6ea5", "#b4651e", "#8a6bb0", "#6b8e23", "#c49a2c", "#5b8fa8", "#9b4d5f", "#7a7a7a"],
                 category_orders={"ward": [WARDS[x] if en else x for x in WARDS]})
    fig.update_layout(height=620, margin=dict(l=10, r=10, t=40, b=10), legend=dict(orientation="h", y=-0.12), title_font_size=14)
    b.plotly_chart(fig, use_container_width=True)
    p = city.pivot(index="industry_code", columns="year", values="employees")
    w21 = c[c.year == yrs[-1]].pivot(index="industry_code", columns="area_jp", values="employees")
    st.caption(t("q3_note", g=(emp[yrs[-1]] / emp[yrs[0]] - 1) * 100, med=p.loc["P", yrs[-1]] - p.loc["P", yrs[0]],
                 medp=(p.loc["P", yrs[-1]] / p.loc["P", yrs[0]] - 1) * 100, aoba=w21.loc["A-R", "青葉区"] / w21.loc["A-R", "仙台市"] * 100,
                 ict=w21.loc["G", "青葉区"] / w21.loc["G", "仙台市"] * 100, fin=w21.loc["J", "青葉区"] / w21.loc["J", "仙台市"] * 100))

    # ④ long run
    st.subheader(t("q4"))
    a, b = st.columns(2)
    cm2 = cm.dropna(subset=["wholesale_sales"])
    cm2 = cm2[cm2.year >= 1974]
    fig = go.Figure()
    fig.add_scatter(x=cm2.year, y=cm2.wholesale_sales / 1e6, name=t("wholesale"), mode="lines+markers", line=dict(color=ACCENT, width=2.5))
    fig.add_scatter(x=cm2.year, y=cm2.retail_sales / 1e6, name=t("retail"), mode="lines+markers", line=dict(color=BLUE, width=1.5))
    for x in (2014, 2016):
        fig.add_vline(x=x, line=dict(color=MUTED, dash="dot", width=1))
    fig.update_layout(height=360, margin=dict(l=10, r=10, t=40, b=10), title=dict(text=t("whole"), font=dict(size=14)),
                      legend=dict(orientation="h", y=-0.15), hovermode="x unified")
    a.plotly_chart(fig, use_container_width=True)
    fig = go.Figure()
    fig.add_scatter(x=mf.year, y=mf.workers, mode="lines", line=dict(color=WARN, width=2.5), name=t("manu"),
                    hovertemplate="%{x}: %{y:,.0f}<extra></extra>")
    for x in (2007, 2020):
        fig.add_vline(x=x, line=dict(color=MUTED, dash="dot", width=1))
    fig.update_layout(height=360, margin=dict(l=10, r=10, t=40, b=10), title=dict(text=t("manu"), font=dict(size=14)),
                      yaxis=dict(rangemode="tozero"), showlegend=False)
    b.plotly_chart(fig, use_container_width=True)
    ci, mi = cm2.set_index("year"), mf.set_index("year")
    wy, my = int(ci.index.max()), int(mi.index.max())
    st.caption(t("q4_note", w91=ci.wholesale_sales[1991] / 1e6, wl=ci.wholesale_sales[wy] / 1e6, wy=wy,
                 wp=(ci.wholesale_sales[wy] / ci.wholesale_sales[1991] - 1) * 100, m91=mi.workers[1991], ml=mi.workers[my], my=my,
                 mp=(mi.workers[my] / mi.workers[1991] - 1) * 100))

    with st.expander(t("data")):
        ck = d["checks"]
        n_ok, n_bad, n_ex = (ck.passed.astype(str) == "True").sum(), (ck.passed.astype(str) == "False").sum(), (ck.passed.astype(str) == "explained").sum()
        st.markdown(
            "- **Source:** 仙台市統計書 (city yearbook), chapters 事業所, 工業, 商業, 市民経済計算 and 労働, newest 15 editions. Tables are found by title; "
            "every value is taken from the newest edition that prints it.\n"
            "- **Jobs:** Hello Work Sendai (仙台公共職業安定所) covers Sendai, Natori, Iwanuma, Watari and Yamamoto, not Sendai alone. General placements "
            "excluding new graduates, part-time included. Fiscal-year figures are monthly sums. From FY2021, applicants who registered online count too.\n"
            "- **City GDP** (市内総生産) comes from the newest edition only (FY2016–2022). The city revises past years with every release and changed the "
            "accounting basis, so older editions' figures are compared (revisions.csv) but not mixed in. Real values are chain-linked, so they don't add up.\n"
            "- **Employees:** private establishments in the economic census activity surveys (経済センサス-活動調査) of 2012, 2016 and 2021; public sector excluded. "
            "The 2009 and 2014 basic surveys use a different design and are left out. The 2021 survey was taken in June 2021, during COVID.\n"
            "- **Long-run tables:** wholesale and retail from the commerce survey (1974–2014) and the economic census (2016, 2021: a method change). Manufacturing: "
            "establishments with 4 or more employees; shipments aren't continuous across 2007, and from 2020 sole proprietors are excluded.\n"
            f"- **Checks ({n_ok} passed, {n_ex} explained, {n_bad} source issue):** printed jobs ratios match the counts in every row; 12 months add up to each "
            "fiscal year; the 16 activities add up to the GDP subtotal and the subtotal plus taxes to GDP; sub-items add up; printed growth rates match; "
            "wards add up to the city and industries to the total in each census; the same census is identical in every edition; former municipalities add "
            "up to the 1982–87 totals. **Source issue:** the 1991 commerce totals are one establishment and one employee more than wholesale + retail."
            if en else
            "- **出典：** 仙台市統計書（事業所・工業・商業・市民経済計算・労働の各章、最新15版）。表は表題で特定し、各値はその値を掲載している最新の版から採用。\n"
            "- **求人：** 仙台公共職業安定所の管轄（仙台・名取・岩沼・亘理・山元）で、仙台市単独ではない。一般紹介（学卒除く、パート含む）。年度値は月別の合計。2021年度からオンライン登録の求職者を含む。\n"
            "- **市内総生産**は最新版のみ（2016〜2022年度）。市は公表のたびに過去の年度を改定し、基準も変更しているため、旧版の値は比較（revisions.csv）のみで混ぜない。実質値は連鎖方式のため合計と一致しない。\n"
            "- **従業者数：** 経済センサス-活動調査（2012・2016・2021年）の民営事業所。公務は含まない。2009・2014年の基礎調査は設計が異なるため除外。2021年はコロナ禍の6月時点。\n"
            "- **長期推移：** 卸売・小売は商業統計（1974〜2014年）と経済センサス（2016・2021年、調査方法の変更）。製造業は従業者4人以上の事業所。出荷額は2007年で不連続、2020年以降は個人経営を含まない。\n"
            f"- **検証（合格{n_ok}件、説明付き{n_ex}件、元データの不整合{n_bad}件）：** 求人倍率と件数の一致（全行）、12か月の合計＝年度値、16産業の合計＝小計、小計＋税−控除＝市内総生産、内訳の合計、増加率、"
            "センサスの区の合計＝市・産業の合計＝全産業、同じセンサスの版間の一致、旧市町の合計（1982〜87年）。**不整合：** 1991年の商業の総数が卸売＋小売より事業所・従業者とも1多い。"
        )
