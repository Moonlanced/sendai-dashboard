"""Fiscal-health page of the Sendai city dashboard.

Data: data/processed/fiscal_health/indicators.csv, produced by scripts/fiscal_health_extract.py from
総務省「地方公共団体の主要財政指標一覧」 FY2005–.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

DATA = Path(__file__).resolve().parent.parent / "data" / "processed" / "fiscal_health"
ACCENT, MUTED, WARN, BLUE, RED = "#1f6f5c", "#9aa6a0", "#b4651e", "#3b6ea5", "#b23a48"
CITY_EN = {"札幌市": "Sapporo", "仙台市": "Sendai", "さいたま市": "Saitama", "千葉市": "Chiba", "横浜市": "Yokohama", "川崎市": "Kawasaki",
           "相模原市": "Sagamihara", "新潟市": "Niigata", "静岡市": "Shizuoka", "浜松市": "Hamamatsu", "名古屋市": "Nagoya",
           "京都市": "Kyoto", "大阪市": "Osaka", "堺市": "Sakai", "神戸市": "Kobe", "岡山市": "Okayama", "広島市": "Hiroshima",
           "北九州市": "Kitakyushu", "福岡市": "Fukuoka", "熊本市": "Kumamoto"}
IND = {  # indicator: (English name, lower is better?, unit, early-warning level for designated cities)
    "財政力指数": ("Fiscal capability index", False, "", None),
    "経常収支比率": ("Current balance ratio (%)", True, "%", None),
    "実質公債費比率": ("Real debt-service ratio (%)", True, "%", 25),
    "将来負担比率": ("Future burden ratio (%)", True, "%", 400),
    "ラスパイレス指数": ("Laspeyres index (staff pay)", None, "", None),
}
EXPLAIN = {
    "財政力指数": {"ja": "標準的な行政需要のうち、自前の税収でまかなえる割合（3年平均）。1を超えると普通交付税が交付されない。高いほど財政に余裕。",
              "en": "How much of a standard level of spending the city covers from its own tax base (3-year average). Above 1, no ordinary allocation tax is paid. Higher = more room."},
    "経常収支比率": {"ja": "毎年入る一般財源のうち、人件費・扶助費・公債費などの経常的な支出に使われる割合。高いほど自由に使えるお金が少ない。",
               "en": "The share of regular general revenue already spent on fixed costs (staff, welfare payments, debt service). Higher = less money free for new things."},
    "実質公債費比率": {"ja": "収入に対する借金返済の重さ（3年平均）。25%で早期健全化基準、35%で財政再生基準。",
                "en": "Debt service relative to revenue (3-year average). 25% triggers the early-warning stage, 35% the fiscal-rebuilding stage."},
    "将来負担比率": {"ja": "将来払う必要のある負債（市債・退職金・第三セクターの債務など）から基金などを引いた額の、収入に対する割合。政令市の早期健全化基準は400%。「－」は実質的な負担がないこと。",
               "en": "Future liabilities (bonds, retirement pay, guarantees for affiliated bodies) minus funds set aside, relative to revenue. The early-warning level for designated cities is 400%. '–' means no net burden."},
    "ラスパイレス指数": {"ja": "市職員の給与水準（国家公務員＝100）。2012・2013年度は国家公務員の給与が臨時に減額されたため、どの自治体も高く出ている。",
                 "en": "City staff pay compared with national civil servants (= 100). FY2012–13 are high everywhere because national salaries were temporarily cut."},
}

T = {
    "title": {"ja": "財政の健全性：仙台は他の政令市と比べてどうか", "en": "Fiscal health: how Sendai compares with the other designated cities"},
    "sub": {
        "ja": "総務省「主要財政指標」2005〜2024年度：20の政令指定都市と宮城県内35市町村",
        "en": "総務省 key fiscal indicators, FY2005–2024: the 20 designated cities and Miyagi's 35 municipalities",
    },
    "rank": {"ja": "政令市20市中{r}位", "en": "{r} of 20"},
    "rank_note": {"ja": "", "en": ""},
    "q1": {"ja": "① 2005年度からの推移", "en": "① Since FY2005"},
    "sendai": {"ja": "仙台市", "en": "Sendai"},
    "avg": {"ja": "政令市平均", "en": "Designated-city average"},
    "nat": {"ja": "全国市町村平均", "en": "All municipalities"},
    "warn": {"ja": "早期健全化基準", "en": "early-warning level"},
    "q1_note": {
        "ja": "仙台市の将来負担比率は2008年度の{fb0:.0f}%から{fy}年度は{fb1:.1f}%に、実質公債費比率は2005年度の{ds0:.1f}%から{ds1:.1f}%に低下し、どちらも政令市平均を下回る。一方、経常収支比率は{cb:.1f}%と高く、自由に使える財源は少ない。財政力指数は2016〜2020年度の0.91から{fc:.2f}に下がった。",
        "en": "Sendai's future burden ratio fell from {fb0:.0f}% in FY2008 to {fb1:.1f}% in FY{fy}, and its real debt-service ratio from {ds0:.1f}% in FY2005 to {ds1:.1f}%; both are below the designated-city average. Its current balance ratio, though, is high at {cb:.1f}%, leaving little free money. The fiscal capability index slipped from 0.91 (FY2016–20) to {fc:.2f}.",
    },
    "q2": {"ja": "② 政令市の比較（{fy}年度）", "en": "② The designated cities compared (FY{fy})"},
    "none": {"ja": "負担なし", "en": "no net burden"},
    "q3": {"ja": "③ 宮城県内の市町村（{fy}年度）", "en": "③ Miyagi's municipalities (FY{fy})"},
    "q3_note": {
        "ja": "右上ほど財政力はあるが硬直的。仙台市の財政力指数は県内{r}位。県内35市町村のうち{nb}団体は将来負担比率が「－」（実質的な負担なし）で、仙台市は負担がある数少ない団体の一つ。ラスパイレス指数は仙台市が県内で最も高い（{lp:.1f}）。",
        "en": "Up and to the right = more fiscal capability but less flexibility. Sendai ranks {r} in Miyagi on fiscal capability. {nb} of Miyagi's 35 municipalities have no net future burden; Sendai is one of the few that do. Sendai's staff pay index is the highest in the prefecture ({lp:.1f}).",
    },
    "x_fc": {"ja": "財政力指数", "en": "Fiscal capability index"},
    "y_cb": {"ja": "経常収支比率（%）", "en": "Current balance ratio (%)"},
    "data": {"ja": "データと注意点", "en": "Data and caveats"},
}


def t(key: str, **kw) -> str:
    return T[key][st.session_state.get("lang", "ja")].format(**kw)


def ordinal(n: int) -> str:
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


@st.cache_data
def load() -> tuple[pd.DataFrame, pd.DataFrame]:
    return pd.read_csv(DATA / "indicators.csv"), pd.read_csv(DATA / "checks.csv")


def rank(df: pd.DataFrame, ind: str, city: str = "仙台市") -> int | None:
    """Rank among designated cities, best first; 'no burden' counts as 0."""
    lower = IND[ind][1]
    if lower is None:
        return None
    s = df.set_index("city")["value"].where(~df.set_index("city")["no_burden"], 0.0).dropna()
    return int(s.rank(ascending=lower, method="min")[city])


def render() -> None:
    lang = st.session_state.get("lang", "ja")
    en = lang == "en"
    d, ck = load()
    fy = int(d.fiscal_year.max())
    des = d[d.group == "designated"]
    sendai = des[des.city == "仙台市"].pivot(index="fiscal_year", columns="indicator", values="value")
    avg = d[(d.group == "average")].pivot_table(index="fiscal_year", columns=["city", "indicator"], values="value")
    latest = des[des.fiscal_year == fy]

    st.title(t("title"))
    st.caption(t("sub"))
    st.caption({"ja": "順位は良い順（財政力指数は高いほど、その他は低いほど良い）。", "en": "Ranks are best first (higher is better for fiscal capability, lower for the others)."}[lang])
    k = st.columns(4)
    for col, ind in zip(k, ["財政力指数", "経常収支比率", "実質公債費比率", "将来負担比率"]):
        r = rank(latest[latest.indicator == ind], ind)
        v = sendai.loc[fy, ind]
        col.metric((IND[ind][0] if en else ind) + f" ({fy})" if en else f"{ind}（{fy}年度）",
                   f"{v:.2f}" if ind == "財政力指数" else f"{v:.1f}%", t("rank", r=ordinal(r) if en else r) + t("rank_note"),
                   delta_color="off")

    # ① trends
    st.subheader(t("q1"))
    inds = ["財政力指数", "経常収支比率", "実質公債費比率", "将来負担比率"]
    fig = make_subplots(rows=2, cols=2, subplot_titles=[IND[i][0] if en else i for i in inds], vertical_spacing=0.14, horizontal_spacing=0.08)
    for n, ind in enumerate(inds):
        r, c = n // 2 + 1, n % 2 + 1
        series = [(sendai[ind], t("sendai"), ACCENT, 3), (avg.get(("政令指定都市", ind)), t("avg"), WARN, 1.5),
                  (avg.get(("全国市町村", ind)), t("nat"), MUTED, 1.5)]
        for s, name, color, width in series:
            if s is None:
                continue
            s = s.dropna()
            fig.add_scatter(x=s.index, y=s.values, name=name, mode="lines+markers" if width == 3 else "lines",
                            line=dict(color=color, width=width), marker=dict(size=5), legendgroup=name, showlegend=n == 0,
                            row=r, col=c, hovertemplate="FY%{x}: %{y}<extra>" + name + "</extra>")
        lvl = IND[ind][3]
        if lvl and ind == "実質公債費比率":
            fig.add_hline(y=lvl, line=dict(color=RED, dash="dot", width=1), row=r, col=c,
                          annotation_text=f"{t('warn')} {lvl}%", annotation_font=dict(size=10, color=RED), annotation_position="top left")
    fig.update_layout(height=620, margin=dict(l=10, r=10, t=40, b=10), legend=dict(orientation="h", y=-0.08), hovermode="x unified")
    st.plotly_chart(fig, use_container_width=True)
    st.caption(t("q1_note", fb0=sendai.loc[2008, "将来負担比率"], fb1=sendai.loc[fy, "将来負担比率"], fy=fy,
                 ds0=sendai.loc[2005, "実質公債費比率"], ds1=sendai.loc[fy, "実質公債費比率"], cb=sendai.loc[fy, "経常収支比率"],
                 fc=sendai.loc[fy, "財政力指数"]) + (" The early-warning level for the future burden ratio (400%) is far above every city, so it isn't drawn." if en
                                                    else "将来負担比率の早期健全化基準（政令市400%）はどの市よりもはるかに高いため、図には描いていない。"))

    # ② ranking
    st.subheader(t("q2", fy=fy))
    ind = st.radio(" ", list(IND), format_func=lambda i: IND[i][0] if en else i, horizontal=True, label_visibility="collapsed")
    L = latest[latest.indicator == ind].copy()
    L["shown"] = L.value.where(~L.no_burden, 0.0)
    lower = IND[ind][1]
    L = L.sort_values("shown", ascending=not (lower is False) if lower is not None else True)
    L["label"] = L.city.map(CITY_EN) if en else L.city
    text = [t("none") if nb else (f"{v:.2f}" if ind == "財政力指数" else f"{v:.1f}") for v, nb in zip(L.value, L.no_burden)]
    fig = go.Figure(go.Bar(x=L.shown, y=L.label, orientation="h", text=text, textposition="outside", cliponaxis=False,
                           marker_color=[ACCENT if c == "仙台市" else "#c9d8cf" for c in L.city]))
    a = avg.get(("政令指定都市", ind))
    if a is not None and fy in a.dropna().index:
        fig.add_vline(x=a[fy], line=dict(color=WARN, dash="dot", width=1.5), annotation_text=f"{t('avg')} {a[fy]:g}",
                      annotation_font=dict(size=11, color=WARN), annotation_position="bottom right")
    fig.update_layout(height=560, margin=dict(l=10, r=50, t=10, b=10), yaxis=dict(autorange="reversed"))
    if ind in ("経常収支比率", "ラスパイレス指数"):
        fig.update_xaxes(range=[L.shown.min() - 5, L.shown.max() + 3])
    st.plotly_chart(fig, use_container_width=True)
    st.caption(EXPLAIN[ind][lang] + ("" if lower is None else (" Best first." if en else "（上ほど良い）")))

    # ③ Miyagi
    m = d[(d.group == "miyagi") & (d.fiscal_year == fy)].pivot(index="city", columns="indicator", values="value")
    nb = d[(d.group == "miyagi") & (d.fiscal_year == fy) & (d.indicator == "将来負担比率") & d.no_burden].city.nunique()
    st.subheader(t("q3", fy=fy))
    fig = go.Figure()
    other = m.drop(index="仙台市")
    fig.add_scatter(x=other["財政力指数"], y=other["経常収支比率"], mode="markers+text", text=other.index, textposition="top center",
                    textfont=dict(size=10, color="#5b6661"), marker=dict(size=9, color="#9fb8ab"), showlegend=False,
                    hovertemplate="%{text}<br>%{x:.2f} / %{y:.1f}%<extra></extra>")
    fig.add_scatter(x=[m.loc["仙台市", "財政力指数"]], y=[m.loc["仙台市", "経常収支比率"]], mode="markers+text", text=[t("sendai")],
                    textposition="middle right", textfont=dict(size=13, color=ACCENT), marker=dict(size=15, color=ACCENT), showlegend=False)
    fig.update_layout(height=520, margin=dict(l=10, r=10, t=10, b=10), xaxis_title=t("x_fc"), yaxis_title=t("y_cb"))
    st.plotly_chart(fig, use_container_width=True)
    r_fc = int(m["財政力指数"].rank(ascending=False, method="min")["仙台市"])
    st.caption(t("q3_note", r=ordinal(r_fc) if en else f"{r_fc}", nb=nb, lp=m.loc["仙台市", "ラスパイレス指数"]))

    with st.expander(t("data")):
        st.markdown(
            "- **Source:** 総務省「地方公共団体の主要財政指標一覧」, one file per fiscal year (designated cities and all municipalities), "
            "FY2005–2024. FY2003–04 are PDF only and not used.\n"
            "- **Averages** are 総務省's: financial capability is a simple average, the other ratios are weighted averages. "
            "The designated-city average covers the cities designated in that year (14 in FY2005, 20 from FY2012).\n"
            "- **'–' in the future burden ratio** means no net burden (funds and expected revenue cover the liabilities); it ranks as 0.\n"
            "- **Early-warning levels** under the 2007 fiscal-soundness law: real debt-service ratio 25% (35% for fiscal rebuilding); "
            "future burden ratio 400% for designated cities, 350% for other municipalities (総務省).\n"
            "- **Laspeyres index:** FY2012–13 values are inflated everywhere by the temporary cut in national civil-servant pay.\n"
            f"- **Checks ({(ck.passed.astype(str) == 'True').sum()} passed):** for every year, the designated-city list is as expected; "
            "the printed average of the fiscal capability index equals the average of the cities; Sendai's values are identical in "
            "the designated-city and all-municipality files."
            if en else
            "- **出典：** 総務省「地方公共団体の主要財政指標一覧」（政令指定都市・全市町村、2005〜2024年度）。2003・2004年度はPDFのみのため未使用。\n"
            "- **平均**は総務省の値（財政力指数は単純平均、その他は加重平均）。政令市平均はその年度の政令市（2005年度14市、2012年度以降20市）。\n"
            "- **将来負担比率の「－」**は実質的な負担がないこと（基金などで負債をまかなえる）。順位では0として扱う。\n"
            "- **早期健全化基準**（財政健全化法）：実質公債費比率25%（財政再生基準35%）、将来負担比率は政令市400%・その他の市町村350%（総務省）。\n"
            "- **ラスパイレス指数：** 2012・2013年度は国家公務員給与の臨時減額により、どの自治体も高い。\n"
            f"- **検証（合格{(ck.passed.astype(str) == 'True').sum()}件）：** 各年度の政令市の一覧、財政力指数の平均（掲載値＝各市の平均）、仙台市の値が政令市ファイルと全市町村ファイルで一致。"
        )
