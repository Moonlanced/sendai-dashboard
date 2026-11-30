"""City finances page of the Sendai city dashboard.

Data: data/processed/finance/*.csv, produced by scripts/finance_extract.py from the 財政 chapter of
the 仙台市統計書.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

DATA = Path(__file__).resolve().parent.parent / "data" / "processed" / "finance"
ACCENT, MUTED, WARN, BLUE = "#1f6f5c", "#9aa6a0", "#b4651e", "#3b6ea5"
PALETTE = ["#1f6f5c", "#3b6ea5", "#b4651e", "#8a6bb0", "#6b8e23", "#c49a2c", "#9b4d5f", "#b9c2bd"]

REV_GROUPS = [("市税", "City tax"), ("国庫支出金", "National subsidies"), ("県支出金", "Prefectural subsidies"),
              ("地方交付税", "Local allocation tax"), ("地方消費税交付金", "Local consumption tax share"), ("市債", "Borrowing (city bonds)")]
SPEND_GROUPS = [("健康福祉費", "Health and welfare"), ("教育費", "Education"), ("土木費", "Public works"), ("公債費", "Debt service"),
                ("総務費", "General administration"), ("市民費", "Citizen services"), ("経済費", "Economy")]
TAX_GROUPS = [("市民税", "Resident tax"), ("固定資産税", "Property tax"), ("都市計画税", "City planning tax"),
              ("市たばこ税", "Tobacco tax"), ("事業所税", "Business office tax")]
OTHER = ("その他", "Other")
ACCOUNTS = [("一般会計", "General account"), ("企業会計", "Public enterprises (subway, sewers, water, gas, hospital, buses)"),
            ("特別会計", "Special accounts")]

T = {
    "title": {"ja": "市の財政：お金はどこから来て、どこへ行くか", "en": "City finances: where the money comes from and where it goes"},
    "sub": {
        "ja": "一般会計の歳入・歳出の決算、市税、市債残高（仙台市統計書「財政」）",
        "en": "Settled revenue and spending of the general account, city taxes and city debt (city yearbook, 財政 chapter)",
    },
    "k_spend": {"ja": "一般会計 歳出（{fy}年度）", "en": "General-account spending (FY{fy})"},
    "k_tax": {"ja": "市税（{fy}年度）", "en": "City tax (FY{fy})"},
    "k_debt": {"ja": "市債残高（{fy}年度末）", "en": "City debt (end of FY{fy})"},
    "k_welfare": {"ja": "健康福祉費の割合", "en": "Health and welfare share"},
    "of_rev": {"ja": "歳入の{v:.0f}%", "en": "{v:.0f}% of revenue"},
    "from_peak": {"ja": "{y}年度末から{v:+.0f}%", "en": "{v:+.0f}% since FY{y}"},
    "was": {"ja": "{y}年度は{v:.0f}%", "en": "{v:.0f}% in FY{y}"},
    "q1": {"ja": "① 一般会計の規模（1970年度〜、決算）", "en": "① Size of the general account (FY1970–, settled)"},
    "rev": {"ja": "歳入", "en": "Revenue"},
    "spend": {"ja": "歳出", "en": "Spending"},
    "q1_note": {
        "ja": "1989年に政令指定都市へ移行。2011・2012年度は震災対応（災害復旧費、国庫支出金、震災復興特別交付税）で約6千億円に。2017年度から県費負担教職員の給与（年約480億円）が市に移り、2018年度からは個人市民税の税源移譲で市税も増加。2020年度は特別定額給付金（約1,073億円）などコロナ関連の歳出が約1,400億円。名目値（物価調整なし）。",
        "en": "Sendai became a designated city (政令指定都市) in 1989. FY2011–12 jumped to about ¥600 billion with the earthquake response (disaster recovery, national subsidies, a special allocation tax). From FY2017 the city pays its schoolteachers' salaries (about ¥48 billion a year, previously paid by Miyagi), and from FY2018 part of the resident tax moved from the prefecture to the city to fund it. FY2020 included about ¥140 billion of COVID-related spending, mostly the ¥100,000-per-person special cash payment (¥107 billion). Nominal yen, not adjusted for inflation.",
    },
    "q2": {"ja": "② 歳入：どこから来るか", "en": "② Revenue: where it comes from"},
    "q3": {"ja": "③ 歳出：何に使われるか", "en": "③ Spending: what it's used for"},
    "bn": {"ja": "億円", "en": "¥ billion"},
    "q23_note": {
        "ja": "市税は歳入の約{tax:.0f}%（{fy}年度）。健康福祉費は{fy0}年度の{w0:.0f}%から{fy}年度は{w1:.0f}%に。教育費は2017年度に倍増（教職員給与の移譲で、新しい事業が増えたわけではない）。各年度の款は市の予算科目で、総務省の決算統計の分類（民生費など）とは異なる。",
        "en": "City tax is about {tax:.0f}% of revenue (FY{fy}). Health and welfare rose from {w0:.0f}% of spending in FY{fy0} to {w1:.0f}% in FY{fy}. Education doubled in FY2017 because of the teacher-salary transfer, not new programmes. The categories are the city's own budget headings (款), not the national classification used in 決算カード (民生費 etc.).",
    },
    "q4": {"ja": "④ 市税の内訳（収入済額）", "en": "④ City tax by type (collected)"},
    "q4_note": {
        "ja": "市民税は{fy0}年度の{a0:,.0f}億円から{fy}年度は{a1:,.0f}億円（2018年度の税源移譲を含む）。固定資産税は{b0:,.0f}億円から{b1:,.0f}億円。収納率（収入済額÷調定額）は{fy0}年度{c0:.1f}%、{fy}年度{c1:.1f}%。",
        "en": "Resident tax rose from ¥{a0b:,.1f} billion in FY{fy0} to ¥{a1b:,.1f} billion in FY{fy} (including the FY2018 tax transfer); property tax from ¥{b0b:,.1f} billion to ¥{b1b:,.1f} billion. Collection rate (collected ÷ assessed): {c0:.1f}% in FY{fy0}, {c1:.1f}% in FY{fy}.",
    },
    "q5": {"ja": "⑤ 市債残高", "en": "⑤ City debt outstanding"},
    "q5a": {"ja": "会計別の年度末残高", "en": "By account, end of fiscal year"},
    "q5b": {"ja": "一般会計の内訳（{fy}年度末）", "en": "General account by purpose (end of FY{fy})"},
    "q5_note": {
        "ja": "市全体の残高は{fyp}年度末の{p:,.0f}億円がピークで、{fy}年度末は{e:,.0f}億円。企業会計（地下鉄・下水道など）は{fa}年度末から{ent_abs:.0f}%減った一方、一般会計は{gen:+.0f}%。一般会計の残高の{rz:.0f}%は臨時財政対策債（国の地方交付税の不足分を、市が代わりに借りる市債）。",
        "en": "Total city debt peaked at ¥{pt:.2f} trillion at the end of FY{fyp} and was ¥{et:.2f} trillion at the end of FY{fy}. Public-enterprise debt (subway, sewers, etc.) is down {ent_abs:.0f}% since FY{fa}, while general-account debt is {gen:+.0f}%. {rz:.0f}% of general-account debt is 臨時財政対策債: bonds the city issues in place of local allocation tax the national government doesn't pay in cash.",
    },
    "data": {"ja": "データと注意点", "en": "Data and caveats"},
}


def t(key: str, **kw) -> str:
    return T[key][st.session_state.get("lang", "ja")].format(**kw)


@st.cache_data
def load() -> dict[str, pd.DataFrame]:
    return {n: pd.read_csv(DATA / f"{n}.csv") for n in
            ["settlements", "revenue", "spending", "taxes", "debt", "debt_purpose", "checks"]}


def grouped(df: pd.DataFrame, groups, total_label="総額") -> pd.DataFrame:
    """fiscal_year × group (billion yen), everything not in `groups` summed into その他."""
    w = df.pivot(index="fiscal_year", columns="item_jp", values="settled_k_yen").fillna(0)
    out = pd.DataFrame({jp: w[jp] for jp, _ in groups})
    out[OTHER[0]] = w[total_label] - out.sum(axis=1)
    return out / 1e6


def stacked(df: pd.DataFrame, groups, en: bool, height=420) -> go.Figure:
    names = dict(groups + [OTHER])
    fig = go.Figure()
    for i, col in enumerate(df.columns):
        fig.add_bar(x=df.index, y=df[col] * 10, name=names[col] if en else col, marker_color=PALETTE[i % len(PALETTE)],
                    hovertemplate="FY%{x}: %{y:,.0f}<extra>" + (names[col] if en else col) + "</extra>")
    fig.update_layout(barmode="stack", height=height, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.12),
                      yaxis_title="¥100 million" if en else "億円", hovermode="x unified")
    return fig


def render() -> None:
    lang = st.session_state.get("lang", "ja")
    en = lang == "en"
    d = load()
    s, rv, sp, tx, db, dp = d["settlements"], d["revenue"], d["spending"], d["taxes"], d["debt"], d["debt_purpose"]
    fy = int(rv.fiscal_year.max())
    fy0 = int(rv.fiscal_year.min())
    R, S = grouped(rv, REV_GROUPS), grouped(sp, SPEND_GROUPS)
    rtot = rv.pivot(index="fiscal_year", columns="item_jp", values="settled_k_yen")["総額"] / 1e6
    stot = sp.pivot(index="fiscal_year", columns="item_jp", values="settled_k_yen")["総額"] / 1e6
    total_debt = db[db.account == "total"].set_index("fiscal_year").end_k_yen / 1e6
    peak_y = int(total_debt.idxmax())

    st.title(t("title"))
    st.caption(t("sub"))
    k = st.columns(4)
    money = (lambda bn: f"¥{bn:,.0f} bn") if en else (lambda bn: f"{bn * 10:,.0f}億円")
    k[0].metric(t("k_spend", fy=fy), money(stot[fy]), None)
    k[1].metric(t("k_tax", fy=fy), money(R.loc[fy, "市税"]),
                t("of_rev", v=R.loc[fy, "市税"] / rtot[fy] * 100), delta_color="off")
    k[2].metric(t("k_debt", fy=fy), f"¥{total_debt[fy] / 1000:.2f}" + ("兆" if not en else " tn"),
                t("from_peak", y=peak_y, v=(total_debt[fy] / total_debt[peak_y] - 1) * 100), delta_color="off")
    k[3].metric(t("k_welfare"), f"{S.loc[fy, '健康福祉費'] / stot[fy] * 100:.0f}%",
                t("was", y=fy0, v=S.loc[fy0, "健康福祉費"] / stot[fy0] * 100), delta_color="off")

    # ① long run
    st.subheader(t("q1"))
    ls = s[s.fiscal_year >= 1970]
    fig = go.Figure()
    fig.add_scatter(x=ls.fiscal_year, y=ls.revenue_general / 1e8, name=t("rev"), mode="lines", line=dict(color=ACCENT, width=2.5))
    fig.add_scatter(x=ls.fiscal_year, y=ls.spending_general / 1e8, name=t("spend"), mode="lines", line=dict(color=WARN, width=1.5))
    for x, lab in [(1989, {"ja": "政令市", "en": "designated city"}), (2011, {"ja": "震災", "en": "earthquake"}),
                   (2017, {"ja": "教職員給与移譲", "en": "teacher salaries"}), (2020, {"ja": "コロナ", "en": "COVID"})]:
        fig.add_vline(x=x, line=dict(color=MUTED, dash="dot", width=1))
        fig.add_annotation(x=x, y=1.0 if x != 2017 else 0.12, yref="paper", text=lab[lang], showarrow=False, xanchor="right",
                           yanchor="top", font=dict(size=11, color="#5b6661"), xshift=-3)
    fig.update_layout(height=380, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.12),
                      yaxis_title="億円" if not en else "¥100 million", hovermode="x unified")
    st.plotly_chart(fig, use_container_width=True)
    st.caption(t("q1_note"))

    # ② ③ revenue and spending mix
    a, b = st.columns(2)
    a.subheader(t("q2"))
    a.plotly_chart(stacked(R, REV_GROUPS, en), use_container_width=True)
    b.subheader(t("q3"))
    b.plotly_chart(stacked(S, SPEND_GROUPS, en), use_container_width=True)
    st.caption(t("q23_note", tax=R.loc[fy, "市税"] / rtot[fy] * 100, fy=fy, fy0=fy0,
                 w0=S.loc[fy0, "健康福祉費"] / stot[fy0] * 100, w1=S.loc[fy, "健康福祉費"] / stot[fy] * 100))

    # ④ taxes
    st.subheader(t("q4"))
    taxes = tx[tx.level == 2].pivot(index="fiscal_year", columns="tax_jp", values="collected_k_yen") / 1e5
    fig = go.Figure()
    names = dict(TAX_GROUPS)
    for i, (jp, _) in enumerate(TAX_GROUPS):
        fig.add_scatter(x=taxes.index, y=taxes[jp], name=names[jp] if en else jp, mode="lines+markers",
                        line=dict(color=PALETTE[i], width=2.5 if i < 2 else 1.5),
                        hovertemplate="FY%{x}: %{y:,.0f}<extra>" + (names[jp] if en else jp) + "</extra>")
    fig.add_vline(x=2018, line=dict(color=MUTED, dash="dot", width=1))
    fig.update_layout(height=360, margin=dict(l=10, r=10, t=10, b=10), legend=dict(orientation="h", y=-0.15),
                      yaxis_title="億円" if not en else "¥100 million", hovermode="x unified")
    st.plotly_chart(fig, use_container_width=True)
    tot = tx[tx.tax_jp == "総額"].set_index("fiscal_year")
    st.caption(t("q4_note", fy0=fy0, fy=fy, a0=taxes.loc[fy0, "市民税"], a1=taxes.loc[fy, "市民税"],
                 b0=taxes.loc[fy0, "固定資産税"], b1=taxes.loc[fy, "固定資産税"], a0b=taxes.loc[fy0, "市民税"] / 10,
                 a1b=taxes.loc[fy, "市民税"] / 10, b0b=taxes.loc[fy0, "固定資産税"] / 10, b1b=taxes.loc[fy, "固定資産税"] / 10,
                 c0=tot.collected_k_yen[fy0] / tot.assessed_k_yen[fy0] * 100, c1=tot.collected_k_yen[fy] / tot.assessed_k_yen[fy] * 100))

    # ⑤ debt
    st.subheader(t("q5"))
    a, b = st.columns([3, 2])
    acc = db[db.account != "total"].pivot(index="fiscal_year", columns="account", values="end_k_yen") / 1e5
    fig = go.Figure()
    for i, (jp, en_name) in enumerate(ACCOUNTS):
        fig.add_bar(x=acc.index, y=acc[jp], name=en_name if en else jp, marker_color=PALETTE[i],
                    hovertemplate="FY%{x}: %{y:,.0f}<extra>" + (en_name if en else jp) + "</extra>")
    fig.add_scatter(x=total_debt.index, y=total_debt * 10, name={"ja": "合計", "en": "Total"}[lang], mode="lines+markers",
                    line=dict(color="#3d4a44", width=1.5), hovertemplate="FY%{x}: %{y:,.0f}<extra>total</extra>")
    fig.update_layout(barmode="stack", height=400, margin=dict(l=10, r=10, t=40, b=10), legend=dict(orientation="h", y=-0.15),
                      title=dict(text=t("q5a"), font=dict(size=14)), yaxis_title="億円" if not en else "¥100 million",
                      yaxis=dict(tickformat=","), xaxis=dict(range=[total_debt.index.min() - 0.6, fy + 0.6]))
    a.plotly_chart(fig, use_container_width=True)
    gp = dp[dp.account == "一般会計"].copy()
    gp["label"] = gp.apply(lambda r: r.purpose if r.group == "普通債" else
                           ("臨時財政対策債" if r.purpose == "臨時財政対策" else ("災害復旧債" if r.group == "災害復旧債" else "その他（減税補填など）")), axis=1)
    en_lab = {"土木": "Roads and public works", "臨時財政対策債": "Temporary fiscal measures bonds", "教育": "Education", "高速鉄道": "Subway (city share)",
              "市民": "Citizen services", "健康福祉": "Health and welfare", "環境": "Environment", "消防": "Fire", "総務": "General administration",
              "災害復旧債": "Disaster recovery", "その他（減税補填など）": "Other (tax-cut compensation etc.)", "水道": "Water (city share)", "経済": "Economy"}
    gp = gp.groupby("label", as_index=False).end.sum().sort_values("end")
    gp["shown"] = gp.label.map(en_lab).fillna(gp.label) if en else gp.label
    fig = go.Figure(go.Bar(x=gp.end / 1e5, y=gp.shown, orientation="h", marker_color=[WARN if x == "臨時財政対策債" else ACCENT for x in gp.label],
                           text=(gp.end / 1e5).map(lambda v: f"{v:,.0f}"), textposition="outside", cliponaxis=False))
    fig.update_layout(height=400, margin=dict(l=10, r=40, t=40, b=10), title=dict(text=t("q5b", fy=fy), font=dict(size=14)),
                      xaxis_title="億円" if not en else "¥100 million")
    b.plotly_chart(fig, use_container_width=True)
    fa = int(acc.index.min())
    gen_total = dp[dp.account == "一般会計"].end.sum()
    rz = dp[(dp.account == "一般会計") & (dp.purpose == "臨時財政対策")].end.sum() / gen_total * 100
    ent = (acc.loc[fy, "企業会計"] / acc.loc[fa, "企業会計"] - 1) * 100
    st.caption(t("q5_note", fyp=peak_y, p=total_debt[peak_y] * 10, fy=fy, e=total_debt[fy] * 10,
                 pt=total_debt[peak_y] / 1000, et=total_debt[fy] / 1000, fa=fa, ent=ent, ent_abs=abs(ent),
                 gen=(acc.loc[fy, "一般会計"] / acc.loc[fa, "一般会計"] - 1) * 100, rz=rz))

    with st.expander(t("data")):
        ck = d["checks"]
        n_ok, n_bad, n_ex = ((ck.passed.astype(str) == v).sum() for v in ("True", "False", "explained"))
        st.markdown(
            "- **Source:** 仙台市統計書, 財政 chapter, newest 15 editions (2011–2025). 決算の推移 is taken from the newest edition; "
            "revenue, spending, taxes and debt come from every edition (each prints two or five years), newest edition wins.\n"
            "- **Settled amounts (決算額)**, not budgets. Nominal yen, not adjusted for inflation. The general account only, except the "
            "debt chart, which covers general, special and public-enterprise accounts.\n"
            "- **Categories** are the city's budget headings (款). Grants that are small or new (法人事業税交付金 etc.) are in 'Other'.\n"
            "- **Context for the jumps:** FY2017 teacher-salary transfer and FY2018 tax transfer (city financial outlook, January 2017); "
            "FY2020 COVID spending (city FY2020 settlement summary).\n"
            f"- **Checks ({n_ok} passed, {n_ex} explained, {n_bad} source issue):** general + special = total every year since 1930; "
            "the 款 add up to 総額; taxes add up to their groups and the total; the three debt accounts add up to the city and purposes to each "
            "account; revenue and spending totals match 決算の推移; city-tax revenue matches the tax table. **Source issue:** from FY2020 the "
            "general-account debt doesn't reconcile (start + borrowed − repaid ≠ end) by ¥5–66 million a year; in FY2024 the gap is in "
            "health-and-welfare bonds. The table doesn't say what else moved the balance."
            if en else
            "- **出典：** 仙台市統計書「財政」（最新15版、2011〜2025年版）。決算の推移は最新版から、歳入・歳出・市税・市債は各版（2〜5年度分ずつ）から採用し、新しい版を優先。\n"
            "- **決算額**（予算ではない）。名目値で物価調整なし。市債のグラフ以外は一般会計のみ。\n"
            "- **区分**は市の予算科目（款）。小さい交付金や新しい交付金（法人事業税交付金など）は「その他」。\n"
            "- **増減の背景：** 2017年度の教職員給与の移譲と2018年度の税源移譲（市の中期財政見通し、2017年1月）、2020年度のコロナ関連（市の令和2年度決算概要）。\n"
            f"- **検証（合格{n_ok}件、説明付き{n_ex}件、元データの不整合{n_bad}件）：** 1930年度以降、一般会計＋特別会計＝総額。款の合計＝総額、税目の合計＝普通税・目的税・総額、"
            "3会計の合計＝市全体、目的別の合計＝各会計、歳入・歳出の総額＝決算の推移、市税の歳入＝市税表の収入済額。**不整合：** 2020年度以降、一般会計の市債が"
            "「前年度末＋借入−償還＝年度末」にならない（年500万〜6,600万円）。2024年度は健康福祉の市債で差が出ている。原因は表からは分からない。"
        )
