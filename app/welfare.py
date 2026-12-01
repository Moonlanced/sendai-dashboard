"""Ageing and welfare page of the Sendai city dashboard.

Data: data/processed/welfare/*.csv (scripts/welfare_extract.py, 仙台市統計書 社会福祉) and the population
pipeline (residents aged 65+, the city's projection).
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

ROOT = Path(__file__).resolve().parent.parent / "data" / "processed"
DATA = ROOT / "welfare"
ACCENT, MUTED, WARN, BLUE, PURPLE = "#1f6f5c", "#9aa6a0", "#b4651e", "#3b6ea5", "#8a6bb0"
LEVELS = ["要支援1", "要支援2", "要介護1", "要介護2", "要介護3", "要介護4", "要介護5"]
LEVEL_EN = {"要支援1": "Support 1", "要支援2": "Support 2", "要介護1": "Care 1", "要介護2": "Care 2", "要介護3": "Care 3",
            "要介護4": "Care 4", "要介護5": "Care 5"}
LEVEL_COLORS = ["#d6e4dc", "#b5cfc1", "#8fb8a4", "#5f9f84", "#3a8a6c", "#24704f", "#14503f"]
GROUP_EN = {"居宅介護サービス": "Home-based services", "地域密着型サービス": "Community-based services", "施設サービス": "Residential facilities"}
HH = ["高齢者世帯", "傷病・障害者世帯", "母子世帯", "その他の世帯"]
HH_EN = {"高齢者世帯": "Elderly households", "傷病・障害者世帯": "Illness or disability", "母子世帯": "Single mothers", "その他の世帯": "Other"}
WARD_EN = {"青葉区": "Aoba", "宮城野区": "Miyagino", "若林区": "Wakabayashi", "太白区": "Taihaku", "泉区": "Izumi"}

T = {
    "title": {"ja": "高齢化と福祉：介護と生活保護はどう変わったか", "en": "Ageing and welfare: how long-term care and public assistance have changed"},
    "sub": {
        "ja": "要支援・要介護認定者、介護保険の給付、生活保護（仙台市統計書「社会福祉」）と高齢者人口",
        "en": "People certified for long-term care, care-insurance benefits and public assistance (city yearbook, 社会福祉), with the population aged 65+",
    },
    "k_cert": {"ja": "要支援・要介護認定者（{fy}年度末）", "en": "Certified for care (end FY{fy})"},
    "k_ben": {"ja": "介護保険の給付（{fy}年度）", "en": "Care-insurance benefits (FY{fy})"},
    "k_pa": {"ja": "生活保護世帯（{fy}年度平均）", "en": "Households on assistance (FY{fy})"},
    "k_old": {"ja": "65歳以上（2050年推計）", "en": "Aged 65+ (2050 projection)"},
    "vs": {"ja": "{y}年度比 {v:+.0f}%", "en": "{v:+.0f}% vs FY{y}"},
    "share": {"ja": "人口の{v:.0f}%", "en": "{v:.0f}% of residents"},
    "q1": {"ja": "① 要支援・要介護認定者と65歳以上人口", "en": "① People certified for care, and residents aged 65+"},
    "old": {"ja": "65歳以上人口（右軸、翌年4月1日）", "en": "Residents 65+ (right axis, 1 April after)"},
    "q1_note": {
        "ja": "認定者は{y0}年度末の{c0:,.0f}人から{y1}年度末は{c1:,.0f}人（{cc:+.0f}%）、65歳以上人口は{oc:+.0f}%。65歳以上100人あたりの認定者は{r0:.1f}人から{r1:.1f}人。最も増えたのは軽度の要支援1（{s1:+.0f}%）。",
        "en": "Certified people rose from {c0:,.0f} (end FY{y0}) to {c1:,.0f} (end FY{y1}), {cc:+.0f}%, while residents aged 65+ rose {oc:+.0f}%. Per 100 residents aged 65+: {r0:.1f} → {r1:.1f}. The lightest level, Support 1, grew most ({s1:+.0f}%).",
    },
    "q2": {"ja": "② 介護保険の給付（年度、億円）", "en": "② Care-insurance benefits (fiscal year, ¥100 million)"},
    "q2_note": {
        "ja": "給付は{y0}年度の{b0:,.0f}億円から{y1}年度は{b1:,.0f}億円（{bc:+.0f}%）。2016年度の居宅介護の減少と地域密着型の増加は、小規模な通所介護が地域密着型サービスに移った制度改正による。",
        "en": "Benefits grew from ¥{b0b:.1f} billion (FY{y0}) to ¥{b1b:.1f} billion (FY{y1}), {bc:+.0f}%. The FY2016 dip in home-based and jump in community-based services is a reclassification: small day-care centres moved into the community-based category that April.",
    },
    "q3": {"ja": "③ 2050年までの高齢者人口（市の推計）", "en": "③ Residents aged 65+ to 2050 and beyond (city projection)"},
    "q3_note": {
        "ja": "市の推計（令和4年推計）では、65歳以上は2020年の{a:,.0f}人から2050年に{b:,.0f}人（{ch:+.0f}%）、人口に占める割合は{s0:.0f}%から{s1:.0f}%になる。",
        "en": "The city's projection (2022) has residents aged 65+ growing from {a:,.0f} (2020) to {b:,.0f} in 2050 ({ch:+.0f}%), from {s0:.0f}% to {s1:.0f}% of the population.",
    },
    "q4": {"ja": "④ 生活保護（年度平均）", "en": "④ Public assistance (fiscal-year average)"},
    "rate": {"ja": "保護率（人口1,000人あたり、右軸）", "en": "Rate per 1,000 residents (right axis)"},
    "wards": {"ja": "区別の保護率（{fy}年度）", "en": "Rate by ward (FY{fy})"},
    "q4_note": {
        "ja": "生活保護の世帯は{y0}年度の{h0:,.0f}から{y1}年度は{h1:,.0f}（{hc:+.0f}%）。増加の{inc:.0f}%は高齢者世帯で、全体の{sh:.0f}%を占める。母子世帯は減少。区別では宮城野区が{hi:.1f}‰、泉区が{lo:.1f}‰。",
        "en": "Households on public assistance rose from {h0:,.0f} (FY{y0}) to {h1:,.0f} (FY{y1}), {hc:+.0f}%. Elderly households account for {inc:.0f}% of the increase and are now {sh:.0f}% of the total; single-mother households fell. By ward the rate ranges from {hi:.1f} per 1,000 in Miyagino to {lo:.1f} in Izumi.",
    },
    "data": {"ja": "データと注意点", "en": "Data and caveats"},
}


def t(key: str, **kw) -> str:
    return T[key][st.session_state.get("lang", "ja")].format(**kw)


@st.cache_data
def load() -> dict[str, pd.DataFrame]:
    d = {n: pd.read_csv(DATA / f"{n}.csv") for n in ["care_certified", "care_benefits", "assistance", "checks"]}
    d["age3"] = pd.read_csv(ROOT / "population" / "age3.csv")
    d["projection"] = pd.read_csv(ROOT / "population" / "projection.csv")
    return d


def render() -> None:
    lang = st.session_state.get("lang", "ja")
    en = lang == "en"
    d = load()
    C = d["care_certified"]
    city = C[C.area_jp == "仙台市"].set_index("fiscal_year")
    B = d["care_benefits"]
    groups = B[B.service.isna() & (B.group != "total")].pivot(index="fiscal_year", columns="group", values="benefits_k_yen") / 1e5
    total = B[B.group == "total"].set_index("fiscal_year").benefits_k_yen / 1e5
    A = d["assistance"]
    ac = A[A.area_jp == "仙台市"].set_index("fiscal_year")
    a3 = d["age3"]
    a3 = a3[a3.area_jp == "仙台市"].set_index("date").age_65_plus
    old = {fy: a3.get(f"{fy + 1}-04-01") for fy in city.index}
    old = pd.Series({k: v for k, v in old.items() if v is not None and pd.notna(v)})
    pr = d["projection"]
    pr = pr[pr.area_jp == "仙台市"].set_index("year")
    fy, y0 = int(city.index.max()), int(city.index.min())

    st.title(t("title"))
    st.caption(t("sub"))
    k = st.columns(4)
    k[0].metric(t("k_cert", fy=fy), f"{city.loc[fy, '総数']:,.0f}", t("vs", y=y0, v=(city.loc[fy, "総数"] / city.loc[y0, "総数"] - 1) * 100),
                delta_color="off")
    k[1].metric(t("k_ben", fy=fy), f"¥{total[fy] / 10:.1f} bn" if en else f"{total[fy]:,.0f}億円",
                t("vs", y=y0, v=(total[fy] / total[y0] - 1) * 100), delta_color="off")
    k[2].metric(t("k_pa", fy=fy), f"{ac.loc[fy, 'households']:,.0f}", t("vs", y=int(ac.index.min()),
                v=(ac.loc[fy, "households"] / ac.loc[ac.index.min(), "households"] - 1) * 100), delta_color="off")
    k[3].metric(t("k_old"), f"{pr.loc[2050, 'age_65_plus']:,.0f}", t("share", v=pr.loc[2050, "age_65_plus"] / pr.loc[2050, "total"] * 100),
                delta_color="off")

    # ① certified
    st.subheader(t("q1"))
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    for lv, col in zip(LEVELS, LEVEL_COLORS):
        name = LEVEL_EN[lv] if en else lv
        fig.add_bar(x=city.index, y=city[lv], name=name, marker_color=col, secondary_y=False,
                    hovertemplate="FY%{x}: %{y:,.0f}<extra>" + name + "</extra>")
    fig.add_scatter(x=old.index, y=old.values, name=t("old"), mode="lines+markers", line=dict(color=WARN, width=2.5), secondary_y=True)
    fig.update_layout(barmode="stack", height=420, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.12),
                      hovermode="x unified")
    fig.update_yaxes(rangemode="tozero", secondary_y=True, showgrid=False)
    st.plotly_chart(fig, use_container_width=True)
    oy0, oy1 = int(old.index.min()), int(old.index.max())
    st.caption(t("q1_note", y0=y0, y1=fy, c0=city.loc[y0, "総数"], c1=city.loc[fy, "総数"], cc=(city.loc[fy, "総数"] / city.loc[y0, "総数"] - 1) * 100,
                 oc=(old[oy1] / old[oy0] - 1) * 100, r0=city.loc[oy0, "総数"] / old[oy0] * 100, r1=city.loc[oy1, "総数"] / old[oy1] * 100,
                 s1=(city.loc[fy, "要支援1"] / city.loc[y0, "要支援1"] - 1) * 100))

    # ② benefits
    st.subheader(t("q2"))
    fig = go.Figure()
    for g, col in [("居宅介護サービス", ACCENT), ("地域密着型サービス", PURPLE), ("施設サービス", BLUE)]:
        name = GROUP_EN[g] if en else g
        fig.add_bar(x=groups.index, y=groups[g], name=name, marker_color=col, hovertemplate="FY%{x}: %{y:,.0f}<extra>" + name + "</extra>")
    fig.add_vline(x=2015.5, line=dict(color=MUTED, dash="dot", width=1))
    fig.update_layout(barmode="stack", height=380, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.12), hovermode="x unified")
    st.plotly_chart(fig, use_container_width=True)
    by0 = int(total.index.min())
    st.caption(t("q2_note", y0=by0, y1=fy, b0=total[by0], b1=total[fy], b0b=total[by0] / 10, b1b=total[fy] / 10,
                 bc=(total[fy] / total[by0] - 1) * 100))

    # ③ projection
    st.subheader(t("q3"))
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_bar(x=pr.index, y=pr.age_65_plus, name={"ja": "65歳以上", "en": "Aged 65+"}[lang], marker_color=[WARN if k == "census" else "#e2b48c" for k in pr.kind],
                secondary_y=False)
    fig.add_scatter(x=pr.index, y=pr.age_65_plus / pr.total * 100, name={"ja": "人口に占める割合（%、右軸）", "en": "Share of residents (%, right axis)"}[lang],
                    mode="lines", line=dict(color=ACCENT, width=2.5), secondary_y=True)
    fig.update_layout(height=360, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.12), hovermode="x unified")
    fig.update_yaxes(rangemode="tozero", secondary_y=True, showgrid=False)
    st.plotly_chart(fig, use_container_width=True)
    st.caption(t("q3_note", a=pr.loc[2020, "age_65_plus"], b=pr.loc[2050, "age_65_plus"], ch=(pr.loc[2050, "age_65_plus"] / pr.loc[2020, "age_65_plus"] - 1) * 100,
                 s0=pr.loc[2020, "age_65_plus"] / pr.loc[2020, "total"] * 100, s1=pr.loc[2050, "age_65_plus"] / pr.loc[2050, "total"] * 100))

    # ④ public assistance
    st.subheader(t("q4"))
    a, b = st.columns([3, 2])
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    for h, col in zip(HH, [WARN, PURPLE, BLUE, MUTED]):
        name = HH_EN[h] if en else h
        fig.add_bar(x=ac.index, y=ac[h], name=name, marker_color=col, secondary_y=False, hovertemplate="FY%{x}: %{y:,.0f}<extra>" + name + "</extra>")
    fig.add_scatter(x=ac.index, y=ac.rate_per_1000, name=t("rate"), mode="lines+markers", line=dict(color=ACCENT, width=2.5), secondary_y=True)
    fig.update_layout(barmode="stack", height=400, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.15), hovermode="x unified")
    fig.update_yaxes(rangemode="tozero", secondary_y=True, showgrid=False)
    a.plotly_chart(fig, use_container_width=True)
    wf = int(A[A.area_jp != "仙台市"].fiscal_year.max())
    w = A[(A.area_jp != "仙台市") & (A.fiscal_year == wf)].sort_values("rate_per_1000")
    fig = go.Figure(go.Bar(x=w.rate_per_1000, y=w.area_jp.map(WARD_EN) if en else w.area_jp, orientation="h", marker_color=ACCENT,
                           text=w.rate_per_1000.map(lambda v: f"{v:.1f}"), textposition="outside", cliponaxis=False))
    fig.add_vline(x=ac.loc[wf, "rate_per_1000"], line=dict(color=WARN, dash="dot"), annotation_text={"ja": "市全体", "en": "city"}[lang],
                  annotation_font=dict(color=WARN, size=11))
    fig.update_layout(height=400, margin=dict(l=10, r=40, t=40, b=10), title=dict(text=t("wards", fy=wf), font=dict(size=14)))
    b.plotly_chart(fig, use_container_width=True)
    p0 = int(ac.index.min())
    inc = (ac.loc[fy, "高齢者世帯"] - ac.loc[p0, "高齢者世帯"]) / (ac.loc[fy, "households"] - ac.loc[p0, "households"]) * 100
    st.caption(t("q4_note", y0=p0, y1=fy, h0=ac.loc[p0, "households"], h1=ac.loc[fy, "households"],
                 hc=(ac.loc[fy, "households"] / ac.loc[p0, "households"] - 1) * 100, inc=inc,
                 sh=ac.loc[fy, "高齢者世帯"] / ac.loc[fy, "households"] * 100, hi=w.rate_per_1000.max(), lo=w.rate_per_1000.min()))

    with st.expander(t("data")):
        ck = d["checks"]
        n_ok, n_ex = (ck.passed.astype(str) == "True").sum(), (ck.passed.astype(str) == "explained").sum()
        st.markdown(
            "- **Source:** 仙台市統計書, 社会福祉 chapter, newest 15 editions (each prints three or five fiscal years). Residents aged 65+ "
            "from the resident registry (population page); the projection is the city's own (令和4年推計).\n"
            "- **Certified for care** counts people at the end of each fiscal year, including the few aged 40–64 (第2号被保険者), so "
            "'per 100 residents aged 65+' is approximate. Benefits are insurance payments, excluding what users pay themselves; FY2011–12 "
            "exclude provisional payments (per the source's footnote).\n"
            "- **Public assistance** figures are fiscal-year averages of monthly counts, excluding suspended cases.\n"
            f"- **Checks ({n_ok} passed, {n_ex} explained):** care levels add up to the total and wards to the city; services add up to "
            "their group and groups to the total; household types add up to the total and wards to the city, within rounding (the figures "
            "are rounded averages, so gaps of 1–2 are logged); values printed in several editions agree except 8 small revisions."
            if en else
            "- **出典：** 仙台市統計書「社会福祉」最新15版（各版3年度または5年度分）。65歳以上人口は住民基本台帳（人口ページ）、推計は市の令和4年推計。\n"
            "- **認定者数**は各年度末で、40〜64歳（第2号被保険者）を含むため、65歳以上100人あたりは概数。給付額は保険給付で利用者負担を含まない。2011・2012年度は概算請求払等を除く（原資料の注）。\n"
            "- **生活保護**は月ごとの数の年度平均で、扶助停止中を除く。\n"
            f"- **検証（合格{n_ok}件、説明付き{n_ex}件）：** 介護度の合計＝総数、区の合計＝市、サービスの合計＝区分の総数、区分の合計＝総数、世帯類型の合計＝総数、区の合計＝市"
            "（平均値の四捨五入による1〜2の差は記録）。複数の版の値は、8件の小さな改定を除き一致。"
        )
