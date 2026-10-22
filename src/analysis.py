"""GB rail punctuality analysis: long-run trend, COVID, seasonality, operator rankings, cancellations and
delay attribution. Reads data/processed/, writes charts/*.png, summary CSVs and key_findings.json."""
import json, pathlib, sqlite3
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

ROOT = pathlib.Path(__file__).resolve().parents[1]
P, C = ROOT / "data" / "processed", ROOT / "charts"
C.mkdir(exist_ok=True)
plt.rcParams.update({"figure.dpi": 110, "axes.spines.top": False, "axes.spines.right": False, "font.size": 10})
NAVY, RED, GREY, AMBER = "#1f3b73", "#c0392b", "#9aa5b1", "#e67e22"
F = {}
def save(fig, name):
    fig.tight_layout(); fig.savefig(C / name, bbox_inches="tight"); plt.close(fig)

ot = pd.read_csv(P / "on_time_periodic.csv", parse_dates=["date"])
ca = pd.read_csv(P / "cancellations_periodic.csv", parse_dates=["date"])
dm = pd.read_csv(P / "delay_minutes_by_cause.csv", parse_dates=["date"])
pp = pd.read_csv(P / "ppm_periodic.csv", parse_dates=["date"])
hist = pd.read_csv(P / "historic_ppm_quarterly_gb.csv", parse_dates=["date"])
sev = pd.read_csv(P / "severe_disruption_days.csv", parse_dates=["date"])
gb = ot[ot.operator == "Great Britain"].sort_values("date").reset_index(drop=True)
latest = gb.iloc[-1]
F["latest_period"] = latest.period_label
# COVID lockdown window (first national lockdown 23 Mar 2020; travel demand recovered through 2021) - shaded as context only
COVID = (pd.Timestamp("2020-03-23"), pd.Timestamp("2021-07-19"))

# 1. Long-run PPM since 1997 (quarterly, weighted by trains planned)
fig, ax = plt.subplots(figsize=(12, 4.8))
ax.plot(hist.date, hist.ppm_pct, color=NAVY, label="PPM % (trains arriving within 5 min, 10 min long-distance)")
ax2 = ax.twinx(); ax2.plot(hist.date, hist.casl_pct, color=RED, alpha=.7, label="CaSL % (cancelled or 30+ min late)")
ax2.spines["top"].set_visible(False); ax2.set_ylabel("CaSL %", color=RED); ax.set_ylabel("PPM %", color=NAVY)
ax.axvspan(*COVID, color=GREY, alpha=.25)
pk = hist.loc[hist.ppm_pct.idxmax()]; lo = hist.loc[hist[hist.date < "2020-01-01"].ppm_pct.idxmin()]
for r, txt in [(pk, "peak"), (lo, "low")]:
    ax.annotate(f"{r.quarter}: {r.ppm_pct:.1f}%", (r.date, r.ppm_pct), xytext=(5, 5 if txt == "peak" else -14), textcoords="offset points", fontsize=8)
ax.set_title("Great Britain rail: Public Performance Measure and CaSL by quarter, 1997 to 2026 (grey = COVID restrictions)")
h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels(); ax.legend(h1 + h2, l1 + l2, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.08), ncol=2)
save(fig, "01_long_run_ppm.png")
hy = hist.assign(fy=np.where(hist.date.dt.month >= 4, hist.date.dt.year, hist.date.dt.year - 1))
fyh = hy.groupby("fy").apply(lambda d: pd.Series({"ppm": np.average(d.ppm_pct, weights=d.trains_planned),
                                                   "casl": np.average(d.casl_pct, weights=d.trains_planned), "q": len(d)}), include_groups=False)
fyh = fyh[fyh.q == 4].round(2); fyh.to_csv(P / "fy_ppm_casl_gb.csv")
F["ppm_peak_quarter"] = [pk.quarter, float(pk.ppm_pct)]
F["ppm_pre2020_low_quarter"] = [lo.quarter, float(lo.ppm_pct)]
F["ppm_fy"] = {f"{int(k)}-{str(int(k) + 1)[2:]}": [float(v.ppm), float(v.casl)] for k, v in fyh.iterrows()
               if k in (1997, 2000, 2001, 2008, 2012, 2013, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025)}
F["ppm_best_fy"] = [f"{int(fyh.ppm.idxmax())}-{str(int(fyh.ppm.idxmax()) + 1)[2:]}", float(fyh.ppm.max())]
F["casl_worst_fy"] = [f"{int(fyh.casl.idxmax())}-{str(int(fyh.casl.idxmax()) + 1)[2:]}", float(fyh.casl.max())]

# 2. On-time (to the minute) and Time-to-3 since 2014, periodic and moving annual average
fig, ax = plt.subplots(figsize=(12, 4.8))
ax.plot(gb.date, gb.on_time_pct, color=NAVY, alpha=.35, lw=1)
ax.plot(gb.date, gb.on_time_maa, color=NAVY, lw=2.2, label="On time (within 59 s), moving annual average")
ax.plot(gb.date, gb.t3_pct, color=AMBER, alpha=.35, lw=1)
ax.plot(gb.date, gb.t3_maa, color=AMBER, lw=2.2, label="Within 3 minutes, moving annual average")
ax.axvspan(*COVID, color=GREY, alpha=.25)
ax.set_ylabel("% of recorded station stops"); ax.legend(frameon=False, loc="lower left")
ax.set_title("GB station stops on time, every 4-week rail period since April 2014 (thin = periodic, thick = MAA; grey = COVID restrictions)")
save(fig, "02_on_time_trend.png")
fy = gb.groupby("fy").agg(on_time=("on_time_pct", "mean"), t3=("t3_pct", "mean"), periods=("period", "count")).round(2)
fy.to_csv(P / "fy_on_time_gb.csv")
F["on_time_fy"] = fy.to_dict(orient="index")
F["on_time_latest_maa"] = [float(latest.on_time_maa), float(latest.t3_maa)]
F["on_time_best_period"] = [gb.loc[gb.on_time_pct.idxmax(), "period_label"], float(gb.on_time_pct.max())]
F["on_time_worst_period"] = [gb.loc[gb.on_time_pct.idxmin(), "period_label"], float(gb.on_time_pct.min())]

# 3. Seasonality by rail period (excluding the COVID year 2020-21 and incomplete years)
full = gb[gb.groupby("fy").period.transform("count") == 13]
full = full[full.fy != "2020-21"]
full = full.assign(dev=full.on_time_pct - full.groupby("fy").on_time_pct.transform("mean"))
sea = full.groupby("period").agg(mean_dev=("dev", "mean"), sd=("dev", "std"), n=("dev", "count")).round(2)
sea.to_csv(P / "seasonality_by_period.csv")
fig, ax = plt.subplots(figsize=(10, 4.5))
ax.bar(sea.index, sea.mean_dev, yerr=sea.sd, color=[RED if v < 0 else NAVY for v in sea.mean_dev], capsize=3)
ax.axhline(0, color="grey", lw=1)
ax.set_xticks(range(1, 14), [f"P{p}\n{m}" for p, m in zip(range(1, 14), ["Apr", "May", "Jun", "Jul", "Jul/Aug", "Aug/Sep", "Sep/Oct", "Oct/Nov", "Nov/Dec", "Dec/Jan", "Jan/Feb", "Feb/Mar", "Mar"])])
ax.set_ylabel("Points vs that year's average")
ax.set_title(f"Seasonality: on-time % by rail period relative to the year's average ({full.fy.nunique()} full years, excl. 2020-21; bars = ±1 SD)")
save(fig, "03_seasonality.png")
F["season_worst_period"] = [int(sea.mean_dev.idxmin()), float(sea.mean_dev.min())]
F["season_best_period"] = [int(sea.mean_dev.idxmax()), float(sea.mean_dev.max())]
F["season_autumn_p7_9"] = float(sea.loc[7:9, "mean_dev"].mean().round(2))
F["season_years"] = sorted(full.fy.unique().tolist())

# 4. Operator league table: latest 13 periods (one year) for on-time, Time-to-3 and cancellations
last13 = sorted(gb.period_label)[-13:]
NON_TOC = ["Great Britain", "England and Wales", "Scotland"]
w = ot[ot.period_label.isin(last13) & ~ot.operator.isin(NON_TOC)].copy()
w["on_time_n"] = w.station_stops * w.on_time_pct / 100; w["t3_n"] = w.station_stops * w.t3_pct / 100
op = w.groupby("operator").agg(stops=("station_stops", "sum"), on_time_n=("on_time_n", "sum"), t3_n=("t3_n", "sum"), periods=("period", "count"))
op["on_time_pct"] = 100 * op.on_time_n / op.stops; op["t3_pct"] = 100 * op.t3_n / op.stops
cw = ca[ca.period_label.isin(last13) & ~ca.operator.isin(NON_TOC)].groupby("operator")[["trains_planned", "cancellation_score"]].sum()
op = op.join(cw)
op["cancellations_pct"] = 100 * op.cancellation_score / op.trains_planned
base = ot[(ot.fy == "2019-20") & ~ot.operator.isin(NON_TOC)].copy(); base["n"] = base.station_stops * base.on_time_pct / 100
b = base.groupby("operator")[["n", "station_stops"]].sum(); op["on_time_2019_20"] = 100 * b.n / b.station_stops
op["change_vs_2019_20"] = op.on_time_pct - op.on_time_2019_20
op = op[op.periods == 13].drop(columns=["on_time_n", "t3_n"]).sort_values("on_time_pct", ascending=False).round(2)
op.to_csv(P / "operator_league_latest_year.csv")
F["league_window"] = [last13[0], last13[-1]]
F["league_best"] = op.on_time_pct.head(3).round(1).to_dict(); F["league_worst"] = op.on_time_pct.tail(3).round(1).to_dict()
F["cancel_worst"] = op.cancellations_pct.sort_values(ascending=False).head(3).round(2).to_dict()
F["cancel_best"] = op.cancellations_pct.sort_values().head(3).round(2).to_dict()
F["n_operators_league"] = int(len(op))
F["operators_worse_than_2019_20"] = int((op.change_vs_2019_20 < 0).sum()); F["operators_with_2019_20"] = int(op.change_vs_2019_20.notna().sum())
fig, axes = plt.subplots(1, 2, figsize=(13, 7.5), sharey=True)
o = op.sort_values("on_time_pct")
axes[0].barh(o.index, o.on_time_pct, color=NAVY); axes[0].barh(o.index, o.t3_pct - o.on_time_pct, left=o.on_time_pct, color=AMBER, alpha=.6)
axes[0].axvline(gb[gb.period_label.isin(last13)].pipe(lambda d: np.average(d.on_time_pct, weights=d.station_stops)), color=RED, ls="--", lw=1)
axes[0].set_title("On time (navy) and within 3 min (amber), % of stops"); axes[0].set_xlim(30, 100)
axes[1].barh(o.index, o.cancellations_pct, color=RED); axes[1].set_title("Cancellations score, % of trains planned")
fig.suptitle(f"Operator league table, last 13 rail periods ({last13[0]} to {last13[-1]}); dashed = GB")
save(fig, "04_operator_league.png")

# 5. Cancellations over time and by responsibility
g = ca[ca.operator == "Great Britain"].sort_values("date")
fig, axes = plt.subplots(1, 2, figsize=(13, 4.5), gridspec_kw={"width_ratios": [2, 1]})
axes[0].plot(g.date, g.cancellations_pct, color=RED, alpha=.4, lw=1, label="Periodic")
axes[0].plot(g.date, g.cancellations_maa, color=RED, lw=2.2, label="Moving annual average")
axes[0].axvspan(*COVID, color=GREY, alpha=.25)
ax2 = axes[0].twinx(); ax2.bar(sev.date, sev.severe_days, width=20, color=GREY, alpha=.6, label="Days of severe disruption")
ax2.set_ylabel("Severely disrupted days in period"); ax2.spines["top"].set_visible(False)
axes[0].set_ylabel("Cancellations score, % of trains planned"); axes[0].legend(frameon=False, loc="upper left")
axes[0].set_title("GB cancellations since April 2019 (grey bars = severely disrupted days)")
resp = g.groupby("fy")[["cs_infrastructure_network_mgmt", "cs_infrastructure_external", "cs_operator_fault", "cs_operator_external"]].sum()
share = resp.div(resp.sum(axis=1), axis=0) * 100
share.columns = ["Infrastructure & network mgmt", "Infrastructure: external", "Operator fault", "Operator: external"]
share.plot.bar(stacked=True, ax=axes[1], color=[NAVY, "#5b7bb5", RED, "#e08a7e"], rot=45, width=.8)
axes[1].set_ylabel("% of cancellation score"); axes[1].legend(frameon=False, fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.25), ncol=2); axes[1].set_xlabel(""); axes[1].set_title("Who was responsible?")
save(fig, "05_cancellations.png")
share.round(1).to_csv(P / "cancellation_responsibility_share.csv")
cfy = g.groupby("fy").apply(lambda d: 100 * d.cancellation_score.sum() / d.trains_planned.sum(), include_groups=False).round(2)
cfy.to_csv(P / "fy_cancellations_gb.csv")
F["cancel_fy"] = cfy.to_dict()
F["cancel_operator_fault_share"] = share["Operator fault"].round(1).to_dict()
F["cancel_peak_period"] = [g.loc[g.cancellations_pct.idxmax(), "period_label"], float(g.cancellations_pct.max())]
F["severe_days_fy"] = sev.groupby("fy").severe_days.sum().astype(int).to_dict()

# 6. Delay attribution (delay minutes by responsible party and cause)
dd = dm.groupby(["fy", "responsible"]).delay_minutes.sum().unstack()
full_fy = dm.groupby("fy").period.nunique(); dd = dd.loc[full_fy[full_fy == 13].index]
dshare = dd.div(dd.sum(axis=1), axis=0) * 100
cause = dm[dm.fy == dd.index[-1]].groupby(["responsible", "cause_group"]).delay_minutes.sum().sort_values(ascending=False)
cause_share = (100 * cause / cause.sum()).round(1)
cause_share.to_csv(P / "delay_cause_share_latest_fy.csv")
fig, axes = plt.subplots(1, 2, figsize=(13, 5))
(dd / 1e6).plot.bar(stacked=True, ax=axes[0], color=[NAVY, "#e08a7e", RED], rot=0); axes[0].set_xlabel("")
axes[0].set_ylabel("Delay minutes (millions)"); axes[0].set_title("Delay minutes by responsible party, full financial years"); axes[0].legend(frameon=False, fontsize=8)
cs = cause_share.head(10)[::-1]
axes[1].barh([f"{r}: {c}" for r, c in cs.index], cs.values, color=[NAVY if r == "Network Rail" else RED for r, _ in cs.index])
axes[1].set_xlabel("% of all delay minutes"); axes[1].set_title(f"Top 10 delay causes, {dd.index[-1]}")
save(fig, "06_delay_attribution.png")
dd.round(0).to_csv(P / "delay_minutes_by_responsible_fy.csv")
F["delay_fy_total_m"] = (dd.sum(axis=1) / 1e6).round(2).to_dict()
F["delay_nr_share"] = dshare["Network Rail"].round(1).to_dict()
F["delay_top_causes_latest"] = {f"{r}: {c}": float(v) for (r, c), v in cause_share.head(5).items()}
F["delay_latest_fy"] = dd.index[-1]

# 7. COVID and the 2022-24 industrial action period: what the periodic data shows
win = {"2019-20 (pre-COVID)": ("2019-04-01", "2020-03-22"), "COVID restrictions (Mar 2020 to Jul 2021)": ("2020-03-23", "2021-07-18"),
       "Jun 2022 to Mar 2024 (national industrial action dispute)": ("2022-06-01", "2024-03-31"),
       "Apr 2024 onwards": ("2024-04-01", "2030-01-01")}
rows = []
for k, (a, z) in win.items():
    o = gb[(gb.date >= a) & (gb.date <= z)]; c_ = g[(g.date >= a) & (g.date <= z)]; s_ = sev[(sev.date >= a) & (sev.date <= z)]
    rows.append({"window": k, "periods": len(o), "on_time_pct": round(o.on_time_pct.mean(), 2), "t3_pct": round(o.t3_pct.mean(), 2),
                 "station_stops_per_period_m": round(o.station_stops.mean() / 1e6, 2),
                 "cancellations_pct": round(100 * c_.cancellation_score.sum() / c_.trains_planned.sum(), 2),
                 "severe_days_per_period": round(s_.severe_days.mean(), 2)})
wt = pd.DataFrame(rows); wt.to_csv(P / "covid_and_dispute_windows.csv", index=False)
F["windows"] = wt.set_index("window").to_dict(orient="index")
fig, ax = plt.subplots(figsize=(10, 4.5))
x = np.arange(len(wt))
ax.bar(x - .2, wt.on_time_pct, .4, color=NAVY, label="On time %")
ax3 = ax.twinx(); ax3.bar(x + .2, wt.cancellations_pct, .4, color=RED, label="Cancellations %"); ax3.spines["top"].set_visible(False)
ax.set_xticks(x, [w.replace(" (", "\n(") for w in wt.window], fontsize=8); ax.set_ylabel("On time % (navy)"); ax3.set_ylabel("Cancellations % (red)")
for i, r in wt.iterrows():
    ax.text(i - .2, r.on_time_pct + .5, f"{r.on_time_pct:.1f}", ha="center", fontsize=8); ax3.text(i + .2, r.cancellations_pct + .05, f"{r.cancellations_pct:.2f}", ha="center", fontsize=8)
ax.set_ylim(0, 85); ax.set_title("Performance in key windows (averages of 4-week periods)")
save(fig, "07_covid_and_dispute_windows.png")

# 8. SQL: operators that improved most vs 2019-20 (SQLite)
con = sqlite3.connect(":memory:"); ot.to_sql("on_time", con, index=False)
sql = pd.read_sql("""
WITH y AS (
  SELECT operator, fy, SUM(station_stops * on_time_pct) / SUM(station_stops) AS on_time
  FROM on_time WHERE operator NOT IN ('Great Britain','England and Wales','Scotland')
  GROUP BY operator, fy HAVING COUNT(*) = 13)
SELECT a.operator, ROUND(a.on_time, 2) AS on_time_2019_20, ROUND(b.on_time, 2) AS on_time_2025_26,
       ROUND(b.on_time - a.on_time, 2) AS change_pts
FROM y a JOIN y b ON a.operator = b.operator AND a.fy = '2019-20' AND b.fy = '2025-26'
ORDER BY change_pts DESC""", con)
sql.to_csv(P / "operator_change_2019_20_to_2025_26.csv", index=False)
F["sql_most_improved"] = sql.head(3).set_index("operator").change_pts.to_dict()
F["sql_most_declined"] = sql.tail(3).set_index("operator").change_pts.to_dict()
(P / "key_findings.json").write_text(json.dumps(F, indent=2, default=str))
print(json.dumps(F, indent=1, default=str))
