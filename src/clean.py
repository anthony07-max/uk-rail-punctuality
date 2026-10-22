"""Parse the raw ORR tables into tidy CSVs in data/processed/.

Rail industry data is reported in 13 four-week "railway periods" per financial year (April to March).
Each period is given a fiscal year, a period number and an approximate mid-point date (for plotting only:
period 1 starts on or near 1 April, and each period is about 28 days).
"""
import pathlib, re
import numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW, OUT = ROOT / "data" / "raw", ROOT / "data" / "processed"
PAT = re.compile(r"Apr (\d{4}) to Mar (\d{4}) \(Period (\d+)\)")

def add_period(df, col):
    m = df[col].str.extract(PAT)
    df["fy_start"] = m[0].astype(int)
    df["period"] = m[2].astype(int)
    df["fy"] = df.fy_start.astype(str) + "-" + (df.fy_start + 1).astype(str).str[2:]
    df["date"] = pd.to_datetime(df.fy_start.astype(str) + "-04-01") + pd.to_timedelta((df.period - 0.5) * 365.25 / 13, unit="D")
    df["date"] = df["date"].dt.normalize()
    df["period_label"] = df.fy + " P" + df.period.astype(str).str.zfill(2)
    return df.drop(columns=[col])

def num(s):
    return pd.to_numeric(s.astype(str).str.replace(",", "").str.replace(r"\[.*\]", "", regex=True).str.strip(), errors="coerce")

def html(name):
    return pd.read_html(RAW / name)[0]

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    # On time (within 59 seconds) and time-to-3/15 at recorded station stops, by operator, from Apr 2014
    t = html("3138_on_time_by_operator.html")
    keep = {"Time Period": "tp", "Operator": "operator", "Recorded station stops": "station_stops",
            "On time within 59 seconds": "on_time_pct", "Time to 3": "t3_pct", "Time to 15": "t15_pct",
            "Minutes 15 plus": "late15_pct", "On time within 59 seconds maa": "on_time_maa", "Time to 3 maa": "t3_maa"}
    t = t[list(keep)].rename(columns=keep)
    for c in list(keep.values())[2:]: t[c] = num(t[c])
    t = add_period(t, "tp")
    t.to_csv(OUT / "on_time_periodic.csv", index=False)

    # Cancellations by operator, from Apr 2019
    c = html("3124_cancellations_by_operator.html")
    c.columns = ["tp", "operator", "trains_planned", "part_cancelled", "full_cancelled", "cancellation_score",
                 "cs_infrastructure_network_mgmt", "cs_infrastructure_external", "cs_operator_fault",
                 "cs_operator_external", "cancellations_pct", "cancellations_maa"]
    for col in c.columns[2:]: c[col] = num(c[col])
    c = add_period(c, "tp")
    c.to_csv(OUT / "cancellations_periodic.csv", index=False)

    # Delay minutes by operator and cause (attribution), from Apr 2019
    d = html("3184_delay_minutes_by_cause.html").rename(columns={"time period": "tp", "train operating company name": "operator"})
    d = d.melt(id_vars=["tp", "operator"], var_name="cause", value_name="delay_minutes")
    d["delay_minutes"] = num(d["delay_minutes"])
    d["responsible"] = np.where(d.cause.str.startswith("NR"), "Network Rail", np.where(d.cause.str.startswith("TOC on Self"),
                                "Train operator (own trains)", "Other train operators"))
    d["cause_group"] = d.cause.str.replace(r"^(NR on TOC|TOC on Self|TOC on TOC)\s+", "", regex=True)
    d = add_period(d, "tp")
    d.to_csv(OUT / "delay_minutes_by_cause.csv", index=False)

    # PPM by operator, from Apr 2019
    p = html("3114a_ppm_by_operator.html").rename(columns={"Time Period": "tp"})
    p = p.melt(id_vars="tp", var_name="operator", value_name="ppm_pct")
    p["ppm_pct"] = num(p["ppm_pct"])
    p["operator_group"] = p.operator.str.extract(r"^(National|Sector|Franchised|Open Access)")[0]
    p["operator"] = p.operator.str.replace(r"^(National|Sector|Franchised|Open Access)\s+", "", regex=True)
    add_period(p, "tp").to_csv(OUT / "ppm_periodic.csv", index=False)

    # Days of severe disruption (GB); periods not listed had zero days
    s = add_period(html("3157a_severe_disruption_days.html").rename(columns={"Time Period": "tp",
                   "Number of severely disrupted days": "severe_days"}), "tp")
    grid = t[t.operator == "Great Britain"][["fy_start", "period", "fy", "date", "period_label"]]
    grid = grid[grid.fy_start >= 2019]
    s = grid.merge(s[["fy_start", "period", "severe_days"]], on=["fy_start", "period"], how="left").fillna({"severe_days": 0})
    s.to_csv(OUT / "severe_disruption_days.csv", index=False)

    # Historic quarterly PPM and CaSL by operator since 1997 -> national figure weighted by trains planned
    frames = {}
    for sheet, name in [("3103a", "trains_planned"), ("3103b", "ppm"), ("3103c", "casl")]:
        x = pd.read_excel(RAW / "3103_historic_ppm_casl_quarterly.ods", sheet_name=sheet, engine="odf", header=3)
        x = x.copy(); x["row"] = range(len(x))  # the three sheets list operators in the same row order; names repeat
        x = x.melt(id_vars=list(x.columns[:4]) + ["row"], var_name="quarter", value_name=name)
        x[name] = num(x[name]); x = x.rename(columns={"Train operator": "operator"})
        frames[name] = x[["row", "operator", "quarter", name]]
    h = (frames["trains_planned"].merge(frames["ppm"].drop(columns="operator"), on=["row", "quarter"])
         .merge(frames["casl"].drop(columns="operator"), on=["row", "quarter"]))
    h = h.dropna(subset=["trains_planned", "ppm"])
    h["quarter"] = h.quarter.str.replace(r"\s*\[p\]", "", regex=True)
    h["on_time"] = h.trains_planned * h.ppm / 100
    h["casl_n"] = h.trains_planned * h.casl / 100
    nat = h.groupby("quarter", as_index=False)[["trains_planned", "on_time", "casl_n"]].sum()
    nat["ppm_pct"] = (100 * nat.on_time / nat.trains_planned).round(2)
    nat["casl_pct"] = (100 * nat.casl_n / nat.trains_planned).round(2)
    nat["date"] = pd.to_datetime(nat.quarter.str.extract(r"^(\w{3}) to \w{3} (\d{4})").agg(" 1 ".join, axis=1), format="%b 1 %Y")
    nat = nat.sort_values("date")[["date", "quarter", "trains_planned", "ppm_pct", "casl_pct"]]
    nat.to_csv(OUT / "historic_ppm_quarterly_gb.csv", index=False)
    h.drop(columns=["on_time", "casl_n"]).to_csv(OUT / "historic_ppm_quarterly_by_operator.csv", index=False)
    print("on time", t.shape, t.date.min().date(), t.date.max().date(), "| cancellations", c.shape,
          "| delay", d.shape, "| ppm", p.shape, "| historic", nat.shape, nat.date.min().date(), nat.date.max().date())

if __name__ == "__main__":
    main()
