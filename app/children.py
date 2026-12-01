"""Children and education page of the Sendai city dashboard.

Data: data/processed/children/*.csv (scripts/children_extract.py, 仙台市統計書 社会福祉 and 教育・文化)
and births from data/processed/population/vitals_monthly.csv.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

ROOT = Path(__file__).resolve().parent.parent / "data" / "processed"
DATA = ROOT / "children"
ACCENT, MUTED, WARN, BLUE, PURPLE = "#1f6f5c", "#9aa6a0", "#b4651e", "#3b6ea5", "#8a6bb0"

T = {
    "title": {"ja": "子ども・教育：少子化に仙台はどう対応しているか", "en": "Children and education: how Sendai is adapting to fewer births"},
    "sub": {
        "ja": "出生数、保育所・認定こども園・幼稚園、小中高校、大学（仙台市統計書「社会福祉」「教育・文化」、人口統計）",
        "en": "Births, nurseries, certified childcare centres and kindergartens, schools and universities (city yearbook and population statistics)",
    },
    "k_births": {"ja": "出生数（{y}年）", "en": "Births ({y})"},
    "k_care": {"ja": "保育所＋こども園の在籍児（{y}年）", "en": "Children in nurseries + centres ({y})"},
    "k_elem": {"ja": "小学生（{y}年）", "en": "Elementary pupils ({y})"},
    "k_univ": {"ja": "大学生・大学院生（{y}年）", "en": "University students ({y})"},
    "vs": {"ja": "{y}年比 {v:+.0f}%", "en": "{v:+.0f}% vs {y}"},
    "q1": {"ja": "① 出生数と就学前の子どもの居場所", "en": "① Births, and where preschool children go"},
    "births": {"ja": "出生数（右軸）", "en": "Births (right axis)"},
    "nursery": {"ja": "保育所", "en": "Nurseries (保育所)"},
    "kodomoen": {"ja": "幼保連携型認定こども園", "en": "Certified childcare centres (認定こども園)"},
    "kindergarten": {"ja": "幼稚園", "en": "Kindergartens (幼稚園)"},
    "q1_note": {
        "ja": "出生数は{bpy}年の{bp:,}人から{by}年は{bl:,}人（{bc:+.0f}%）。幼稚園の在園児は{ky0}年の{k0:,.0f}人から{k1:,.0f}人に減少。保育所の在籍児は{npy}年の{np:,.0f}人をピークに{n1:,.0f}人に減ったが、同じ時期に幼保連携型認定こども園が{c1:,.0f}人まで増えた。小規模保育・企業主導型・認可外保育施設は含まない。",
        "en": "Births fell from {bp:,} in {bpy} to {bl:,} in {by} ({bc:+.0f}%). Kindergarten enrolment fell from {k0:,.0f} ({ky0}) to {k1:,.0f}. Nursery enrolment peaked at {np:,.0f} in {npy} and is now {n1:,.0f}, while certified childcare centres grew to {c1:,.0f} over the same years. Small-scale, workplace and unlicensed childcare are not included.",
    },
    "q2": {"ja": "② 保育所：定員と在籍児（各年4月1日）", "en": "② Nurseries: places and children (1 April)"},
    "places": {"ja": "定員", "en": "Places"},
    "children": {"ja": "在籍児", "en": "Children enrolled"},
    "under3": {"ja": "うち3歳未満", "en": "of whom under 3"},
    "facilities": {"ja": "施設数（右軸）", "en": "Facilities (right axis)"},
    "q2_note": {
        "ja": "保育所の在籍児は{lo}年まで定員を上回っていた（定員の弾力運用）。{y}年は定員{p:,.0f}人に対し在籍{c:,.0f}人。3歳未満の割合は{u:.0f}%。",
        "en": "Until {lo}, nurseries enrolled more children than their nominal places (places can be exceeded within limits). In {y}: {p:,.0f} places, {c:,.0f} children, {u:.0f}% of them under 3.",
    },
    "q3": {"ja": "③ 小学校・中学校・高校の児童生徒数", "en": "③ Pupils in elementary, junior high and high schools"},
    "elementary": {"ja": "小学校", "en": "Elementary"},
    "junior_high": {"ja": "中学校", "en": "Junior high"},
    "high_school": {"ja": "高校", "en": "High school"},
    "q3_note": {
        "ja": "{y0}年からの変化：小学生{e:+.0f}%、中学生{j:+.0f}%、高校生{h:+.0f}%。学校数は小学校{s0}→{s1}校、中学校{m0}→{m1}校。出生数が大きく減った2019年以降に生まれた子どもは、2026年度から小学校に入学する。",
        "en": "Change since {y0}: elementary {e:+.0f}%, junior high {j:+.0f}%, high school {h:+.0f}%. Elementary schools went from {s0} to {s1}, junior highs from {m0} to {m1}. Children born from 2019, when births fell fastest, start elementary school from April 2026, so most of the fall in births has yet to reach the schools.",
    },
    "q4": {"ja": "④ 学都・仙台：大学生と大学等進学率", "en": "④ A university city: students and university-going rate"},
    "undergrad": {"ja": "学部・その他", "en": "Undergraduate and other"},
    "graduate": {"ja": "大学院", "en": "Graduate school"},
    "rate": {"ja": "市内高校卒業者の大学等進学率（%）", "en": "University-going rate of Sendai high-school graduates (%)"},
    "q4_note": {
        "ja": "市内の大学（{n}校）の学生は{y}年に{s:,.0f}人で、2007年以降で最多。市内の高校卒業者の大学等進学率は{r0y}年の{r0:.1f}%から{r1y}年は{r1:.1f}%に上昇。卒業者数は{g0:,.0f}人から{g1:,.0f}人に減少。",
        "en": "Sendai's {n} universities had {s:,.0f} students in {y}, the most since 2007. The share of Sendai high-school graduates going on to university or junior college rose from {r0:.1f}% ({r0y}) to {r1:.1f}% ({r1y}), while the number of graduates fell from {g0:,.0f} to {g1:,.0f}.",
    },
    "data": {"ja": "データと注意点", "en": "Data and caveats"},
}


def t(key: str, **kw) -> str:
    return T[key][st.session_state.get("lang", "ja")].format(**kw)


@st.cache_data
def load() -> dict[str, pd.DataFrame]:
    d = {n: pd.read_csv(DATA / f"{n}.csv") for n in ["preschool", "schools", "progression", "checks"]}
    v = ROOT / "population" / "vitals_monthly.csv"
    if v.exists():
        b = pd.read_csv(v)
        b = b[b.area_jp == "仙台市"].assign(year=lambda x: x.month.str[:4].astype(int))
        cnt = b.groupby("year").births.agg(["sum", "count"])
        d["births"] = cnt[cnt["count"] == 12]["sum"]
    else:
        d["births"] = pd.Series(dtype=float)
    return d


def render() -> None:
    lang = st.session_state.get("lang", "ja")
    en = lang == "en"
    d = load()
    pre, sch, prog, births = d["preschool"], d["schools"], d["progression"], d["births"]
    P = pre.pivot(index="year", columns="kind", values="children")
    S = sch.pivot(index="year", columns="kind", values="pupils")
    N = pre[pre.kind == "nursery"].set_index("year")
    y = int(P.index.max())
    by = int(births.index.max()) if len(births) else None

    st.title(t("title"))
    st.caption(t("sub"))
    k = st.columns(4)
    if by:
        bpy = int(births.idxmax() if births.loc[2007:].empty else births.loc[2007:].idxmax())
        k[0].metric(t("k_births", y=by), f"{births[by]:,}", t("vs", y=bpy, v=(births[by] / births[bpy] - 1) * 100), delta_color="off")
    care = P.loc[y, "nursery"] + P.loc[y, "kodomoen"]
    k[1].metric(t("k_care", y=y), f"{care:,.0f}", None)
    k[2].metric(t("k_elem", y=y), f"{S.loc[y, 'elementary']:,.0f}", t("vs", y=2007, v=(S.loc[y, "elementary"] / S.loc[2007, "elementary"] - 1) * 100),
                delta_color="off")
    k[3].metric(t("k_univ", y=y), f"{S.loc[y, 'university']:,.0f}", t("vs", y=2007, v=(S.loc[y, "university"] / S.loc[2007, "university"] - 1) * 100),
                delta_color="off")

    # ① births and preschool
    st.subheader(t("q1"))
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    for kind, col in [("nursery", ACCENT), ("kodomoen", PURPLE), ("kindergarten", BLUE)]:
        s = P[kind].dropna()
        fig.add_bar(x=s.index, y=s.values, name=t(kind), marker_color=col, secondary_y=False,
                    hovertemplate="%{x}: %{y:,.0f}<extra>" + t(kind) + "</extra>")
    if by:
        b = births.loc[2006:]
        fig.add_scatter(x=b.index, y=b.values, name=t("births"), mode="lines+markers", line=dict(color=WARN, width=2.5),
                        secondary_y=True, hovertemplate="%{x}: %{y:,}<extra>births</extra>")
    fig.update_layout(barmode="stack", height=420, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.12),
                      hovermode="x unified")
    fig.update_yaxes(rangemode="tozero", secondary_y=True, showgrid=False)
    st.plotly_chart(fig, use_container_width=True)
    if by:
        npy = int(P.nursery.idxmax())
        st.caption(t("q1_note", bp=int(births[bpy]), bpy=bpy, bl=int(births[by]), by=by, bc=(births[by] / births[bpy] - 1) * 100,
                     ky0=2007, k0=P.loc[2007, "kindergarten"], k1=P.loc[y, "kindergarten"], np=P.nursery.max(), npy=npy,
                     n1=P.loc[y, "nursery"], c1=P.loc[y, "kodomoen"]))

    # ② nurseries
    st.subheader(t("q2"))
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    for col, name, color, width in [("places", t("places"), MUTED, 2), ("children", t("children"), ACCENT, 3), ("under3", t("under3"), WARN, 2)]:
        fig.add_scatter(x=N.index, y=N[col], name=name, mode="lines+markers", line=dict(color=color, width=width), secondary_y=False)
    fig.add_bar(x=N.index, y=N.facilities, name=t("facilities"), marker_color="#e3ebe5", opacity=0.7, secondary_y=True)
    fig.update_layout(height=380, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.12), hovermode="x unified")
    fig.update_yaxes(rangemode="tozero", secondary_y=False)
    fig.update_yaxes(rangemode="tozero", secondary_y=True, showgrid=False)
    st.plotly_chart(fig, use_container_width=True)
    st.caption(t("q2_note", lo=int(N[N.children > N.places].index.max()), y=y, p=N.loc[y, "places"], c=N.loc[y, "children"], u=N.loc[y, "under3"] / N.loc[y, "children"] * 100))

    # ③ schools
    st.subheader(t("q3"))
    fig = go.Figure()
    for kind, color in [("elementary", ACCENT), ("junior_high", BLUE), ("high_school", PURPLE)]:
        fig.add_scatter(x=S.index, y=S[kind], name=t(kind), mode="lines+markers", line=dict(color=color, width=2.5),
                        hovertemplate="%{x}: %{y:,.0f}<extra>" + t(kind) + "</extra>")
    fig.update_layout(height=360, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.12), yaxis=dict(rangemode="tozero"),
                      hovermode="x unified")
    st.plotly_chart(fig, use_container_width=True)
    sc = sch.pivot(index="year", columns="kind", values="schools")
    y0 = int(S.index.min())
    st.caption(t("q3_note", y0=y0, e=(S.loc[y, "elementary"] / S.loc[y0, "elementary"] - 1) * 100,
                 j=(S.loc[y, "junior_high"] / S.loc[y0, "junior_high"] - 1) * 100, h=(S.loc[y, "high_school"] / S.loc[y0, "high_school"] - 1) * 100,
                 s0=int(sc.loc[y0, "elementary"]), s1=int(sc.loc[y, "elementary"]), m0=int(sc.loc[y0, "junior_high"]), m1=int(sc.loc[y, "junior_high"])))

    # ④ university city
    st.subheader(t("q4"))
    a, b = st.columns(2)
    U = sch[sch.kind == "university"].set_index("year")
    fig = go.Figure()
    fig.add_bar(x=U.index, y=U.pupils - U.graduate, name=t("undergrad"), marker_color=ACCENT)
    fig.add_bar(x=U.index, y=U.graduate, name=t("graduate"), marker_color=PURPLE)
    fig.update_layout(barmode="stack", height=360, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.12), hovermode="x unified")
    a.plotly_chart(fig, use_container_width=True)
    g = prog.set_index("year")
    fig = go.Figure(go.Scatter(x=g.index, y=g.university_rate, mode="lines+markers+text", text=g.university_rate.map(lambda v: f"{v:.1f}"),
                               textposition="top center", line=dict(color=WARN, width=2.5), textfont=dict(size=10)))
    fig.update_layout(height=360, margin=dict(l=10, r=10, t=40, b=10), title=dict(text=t("rate"), font=dict(size=14)),
                      yaxis=dict(range=[50, 75]))
    b.plotly_chart(fig, use_container_width=True)
    r0y, r1y = int(g.index.min()), int(g.index.max())
    st.caption(t("q4_note", n=int(U.loc[y, "schools"]), y=y, s=U.loc[y, "pupils"], r0=g.loc[r0y, "university_rate"], r0y=r0y,
                 r1=g.loc[r1y, "university_rate"], r1y=r1y, g0=g.loc[r0y, "graduates"], g1=g.loc[r1y, "graduates"]))

    with st.expander(t("data")):
        ck = d["checks"]
        n_ok, n_bad = (ck.passed.astype(str) == "True").sum(), (ck.passed.astype(str) == "False").sum()
        st.markdown(
            "- **Source:** 仙台市統計書, chapters 社会福祉 (保育所の概況) and 教育・文化 (from 文部科学省 学校基本調査), newest 15 editions; "
            "births from the city's monthly population reports (population page).\n"
            "- **Dates:** nurseries on 1 April, schools on 1 May, high-school graduates in March of each year.\n"
            "- **Not included:** small-scale childcare (小規模保育), workplace and unlicensed childcare, and certified centres other than the "
            "幼保連携型 type, so the preschool bars are not every child in care. The yearbook has no waiting-list (待機児童) figures.\n"
            "- **Universities:** students are counted where their department is, staff where the university's head office is. "
            "University-going rate = graduates entering university, junior college or equivalent ÷ graduates of high schools in Sendai "
            "(students may live outside the city).\n"
            f"- **Checks ({n_ok} passed, {n_bad} source issue):** totals = boys + girls for every school type and year; municipal + private "
            "nurseries = total; graduates by ward add up to the city; university-bound ÷ graduates = the printed rate; every value printed "
            "in more than one edition agrees. **Source issue:** the 2017 edition's university table repeats one row and shifts others, so "
            "that edition's table isn't used (the other editions cover the same years)."
            if en else
            "- **出典：** 仙台市統計書「社会福祉」（保育所の概況）「教育・文化」（文部科学省「学校基本調査」による）最新15版。出生数は人口ページと同じ推計人口の月報。\n"
            "- **基準日：** 保育所は4月1日、学校は5月1日、高校卒業者は各年3月。\n"
            "- **含まないもの：** 小規模保育・企業主導型・認可外保育施設、幼保連携型以外の認定こども園。そのため就学前の棒グラフはすべての子どもではない。統計書に待機児童数はない。\n"
            "- **大学：** 学生数は学科の所在地、教職員数は本部の所在地による。大学等進学率は市内の高校の卒業者に占める大学・短大等への進学者の割合（市外在住の生徒を含む）。\n"
            f"- **検証（合格{n_ok}件、元データの誤り{n_bad}件）：** 全学校種・全年度で総数＝男＋女、市立＋私立＝保育所の総数、区別の卒業者の合計＝市、進学者÷卒業者＝掲載の進学率、"
            "複数の版に載る値はすべて一致。**誤り：** 平成29年版の大学の表は行がずれて同じ行が重複しているため使用せず、他の版の値を使用。"
        )
