"""Streamlit dashboard: GB rail punctuality (ORR data). Run: streamlit run app/streamlit_app.py"""
import json, pathlib
import pandas as pd, plotly.express as px, streamlit as st

P = pathlib.Path(__file__).resolve().parents[1] / "data" / "processed"
st.set_page_config(page_title="GB Rail Punctuality", layout="wide")

@st.cache_data
def load():
    r = lambda n, **k: pd.read_csv(P / n, **k)
    return (r("on_time_periodic.csv", parse_dates=["date"]), r("cancellations_periodic.csv", parse_dates=["date"]),
            r("delay_minutes_by_cause.csv", parse_dates=["date"]), r("historic_ppm_quarterly_gb.csv", parse_dates=["date"]),
            r("operator_league_latest_year.csv"), r("seasonality_by_period.csv"), json.loads((P / "key_findings.json").read_text()))
ot, ca, dm, hist, league, sea, F = load()
NON_TOC = ["Great Britain", "England and Wales", "Scotland"]

st.title("Great Britain rail punctuality")
st.caption(f"Office of Rail and Road passenger rail performance statistics (Open Government Licence v3.0), latest rail period {F['latest_period']}. "
           "Built by Anthony Adusei-Poku (github.com/anthony07-max).")
fy = F["on_time_fy"]
c = st.columns(4)
c[0].metric("On time (to the minute), MAA", f"{F['on_time_latest_maa'][0]:.1f}%", f"{F['on_time_latest_maa'][0] - fy['2019-20']['on_time']:+.1f} pts vs 2019-20")
c[1].metric("Within 3 minutes, MAA", f"{F['on_time_latest_maa'][1]:.1f}%", f"{F['on_time_latest_maa'][1] - fy['2019-20']['t3']:+.1f} pts vs 2019-20")
c[2].metric("Cancellations 2025-26", f"{F['cancel_fy']['2025-26']:.2f}%", f"{F['cancel_fy']['2025-26'] - F['cancel_fy']['2019-20']:+.2f} pts vs 2019-20", delta_color="inverse")
c[3].metric("Delay minutes 2025-26", f"{F['delay_fy_total_m']['2025-26']:.1f}m", f"Network Rail-caused: {F['delay_nr_share']['2025-26']}%", delta_color="off")

t1, t2, t3, t4, t5 = st.tabs(["Trends", "Operators", "Seasonality", "Cancellations", "Delay causes"])
with t1:
    ops = st.multiselect("Operators", sorted(ot.operator.unique()), default=["Great Britain"])
    metric = st.selectbox("Measure", ["on_time_pct", "t3_pct", "t15_pct", "on_time_maa", "t3_maa"],
                          format_func={"on_time_pct": "On time (within 59 s), %", "t3_pct": "Within 3 min, %", "t15_pct": "Within 15 min, %",
                                       "on_time_maa": "On time, moving annual average", "t3_maa": "Within 3 min, moving annual average"}.get)
    st.plotly_chart(px.line(ot[ot.operator.isin(ops)], x="date", y=metric, color="operator", hover_data=["period_label"]), width="stretch")
    st.subheader("Long run: Public Performance Measure since 1997 (quarterly)")
    st.plotly_chart(px.line(hist, x="date", y=["ppm_pct", "casl_pct"]), width="stretch")
with t2:
    st.write(f"Last 13 rail periods: {F['league_window'][0]} to {F['league_window'][1]}")
    sort = st.radio("Rank by", ["on_time_pct", "t3_pct", "cancellations_pct", "change_vs_2019_20"], horizontal=True)
    lg = league.sort_values(sort, ascending=(sort == "cancellations_pct"))
    st.plotly_chart(px.bar(lg, x=sort, y="operator", orientation="h", height=700).update_yaxes(autorange="reversed"), width="stretch")
    st.dataframe(lg, width="stretch", hide_index=True)
with t3:
    st.plotly_chart(px.bar(sea.reset_index(), x="period", y="mean_dev", error_y="sd",
                           labels={"mean_dev": "Points vs that year's average", "period": "Rail period (1 = April)"}), width="stretch")
    op = st.selectbox("Operator heatmap", sorted(ot.operator.unique()), index=sorted(ot.operator.unique()).index("Great Britain"))
    hm = ot[ot.operator == op].pivot_table(index="fy", columns="period", values="on_time_pct")
    st.plotly_chart(px.imshow(hm, aspect="auto", color_continuous_scale="RdYlGn", labels={"color": "On time %"}), width="stretch")
with t4:
    ops = st.multiselect("Operators ", sorted(ca.operator.unique()), default=["Great Britain"])
    st.plotly_chart(px.line(ca[ca.operator.isin(ops)], x="date", y="cancellations_pct", color="operator"), width="stretch")
    g = ca[ca.operator.isin(ops)].groupby("fy")[["cs_infrastructure_network_mgmt", "cs_infrastructure_external", "cs_operator_fault", "cs_operator_external"]].sum()
    st.plotly_chart(px.bar(g.div(g.sum(axis=1), axis=0).mul(100).reset_index(), x="fy", y=g.columns.tolist(),
                           title="Cancellation score by responsibility (%)"), width="stretch")
with t5:
    op = st.selectbox("Operator", ["All operators"] + sorted(dm.operator.unique()))
    d = dm if op == "All operators" else dm[dm.operator == op]
    yr = st.selectbox("Financial year", sorted(d.fy.unique(), reverse=True))
    x = d[d.fy == yr].groupby(["responsible", "cause_group"], as_index=False).delay_minutes.sum()
    st.plotly_chart(px.sunburst(x, path=["responsible", "cause_group"], values="delay_minutes"), width="stretch")
    st.plotly_chart(px.bar(d.groupby(["fy", "responsible"], as_index=False).delay_minutes.sum(), x="fy", y="delay_minutes", color="responsible"), width="stretch")
