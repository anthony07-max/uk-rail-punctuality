# GB rail punctuality: trains, operators and delays, 1997 to 2026

An end-to-end analysis of Great Britain's passenger rail performance using the **Office of Rail and Road (ORR)**
official statistics: on-time performance to the minute, the Public Performance Measure (PPM), cancellations,
operator league tables, seasonality and **delay attribution** (who caused the delay minutes, and why).
The pipeline scrapes ORR's published data tables, tidies them, analyses them in pandas and SQL (SQLite),
and serves an interactive Streamlit dashboard.

Author: Anthony Adusei-Poku ([@anthony07-max](https://github.com/anthony07-max))

![Long-run PPM](charts/01_long_run_ppm.png)

## Key findings (latest data: rail period 6 of 2026-27, to late August 2026)

| Great Britain | 2019-20 (pre-COVID) | 2020-21 (COVID) | 2025-26 |
|---|---|---|---|
| Station stops on time (within 59 seconds) | 64.9% | 80.3% | **66.7%** |
| Station stops within 3 minutes | 83.9% | 93.1% | **84.7%** |
| PPM (trains within 5/10 minutes) | 86.2% | 93.4% | **85.6%** |
| Cancellations score (% of trains planned) | 3.41% | 2.07% | **3.53%** |
| CaSL (cancelled or 30+ min late) | 4.83% | 2.88% | **5.12%** |
| Delay minutes | 16.9m | 6.7m | **16.8m** |

1. **Punctuality has not returned to its 2010s level.** Weighted by trains planned, national PPM ran at 90.6-91.6% each year from 2008-09 to 2012-13. It slipped to
   86.2% by 2019-20 and has stayed at 85-86% since 2022-23 (85.6% in 2025-26). The lowest quarter before 2020 was Oct to Dec 2000 (65.1%).
   CaSL hit its worst full financial year in 2024-25 (5.68%).
2. **COVID was the railway's best period for punctuality.** With fewer trains and passengers, PPM hit a record 96.2% (Apr to Jun 2020).
   On-time arrivals averaged 79.6% across the restriction period, against 65.0% in 2019-20. The gains disappeared as traffic returned. On-time
   performance was 67.7% in 2022-23 and 66.7% in 2025-26, a little above pre-COVID. The current moving annual average is **65.6%**.
3. **Autumn costs about 9 points.** Across 11 full years (excluding 2020-21), rail period 9 (roughly November to early December) runs
   **8.9 points below** that year's average on-time rate, and periods 7-9 average 5.5 points below. Period 1 (April) is the best (+5.1). The
   worst single period on record was 2016-17 P9 (49.7% on time).
4. **Operators vary hugely.** Over the latest 13 periods (2025-26 P7 to 2026-27 P6), Greater Anglia (78.7% on time), Elizabeth line (76.8%)
   and Chiltern (75.6%) lead. Avanti West Coast (36.1%), Grand Central (42.6%) and CrossCountry (43.4%) trail. Long-distance operators fill the
   bottom of the table. CrossCountry (8.2%) and Avanti (7.4%) also have the most cancellations. Chiltern (1.8%) and ScotRail (2.0%) have the fewest.
5. **Biggest movers since 2019-20** (full-year on-time %, SQL query): West Midlands Trains +13.7 points (52.8% to 66.5%), Greater Anglia +10.5,
   LNER +10.1. Heathrow Express -9.5, c2c -6.2 and Great Western -5.9 declined. 13 of the 23 operators with a 2019-20 baseline are less punctual now.
6. **Network Rail causes most delay.** Network Rail (infrastructure and network management) was responsible for 61.9% of the 16.8m delay minutes in
   2025-26, up from 57.9% in 2019-20. The largest causes were non-track assets (signals, power and similar, 17.6%), network management and
   other causes (17.6%), external events (14.8%) and operators' own fleet (10.8%).
7. **Cancellations: operator-caused share is falling.** Operator fault made up 49-54% of the cancellation score from 2019-20 to 2024-25. It fell to 43.4% in
   2025-26. The worst single period was 2022-23 P10 (around December 2022), with 7.95% of trains cancelled, during a period with 16 days of severe disruption.
8. **Industrial action: what the data does and does not show.** During the national dispute period (June 2022 to March 2024), cancellations averaged
   3.82% and on-time 67.1%. Since April 2024 the figures are 3.91% and 66.6%, so they are no better after the dispute ended. ORR's tables do not
   isolate strike days: trains removed from the timetable in advance are not counted as planned. So this analysis does not claim a strike effect on these measures.

| | |
|---|---|
| ![](charts/02_on_time_trend.png) | ![](charts/03_seasonality.png) |
| ![](charts/05_cancellations.png) | ![](charts/07_covid_and_dispute_windows.png) |

![](charts/04_operator_league.png)
![](charts/06_delay_attribution.png)

## Data sources and licence
All data is from the [ORR data portal](https://dataportal.orr.gov.uk/statistics/performance/passenger-rail-performance/),
*Passenger rail performance* statistics (Office of Rail and Road, based on Network Rail data). It is published under the
[Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
Contains public sector information licensed under the OGL v3.0.

| ORR table | Coverage | Used for |
|---|---|---|
| [3138](https://dataportal.orr.gov.uk/statistics/performance/passenger-rail-performance/table-3138-train-punctuality-at-recorded-station-stops-by-operator-periodic/) Train punctuality at recorded station stops by operator (periodic) | Apr 2014 onwards | On time, Time to 3, seasonality, league |
| [3124](https://dataportal.orr.gov.uk/statistics/performance/passenger-rail-performance/table-3124-trains-planned-and-cancellations-by-operator-periodic/) Trains planned and cancellations by operator (periodic) | Apr 2019 onwards | Cancellations and responsibility |
| [3184](https://dataportal.orr.gov.uk/statistics/performance/passenger-rail-performance/table-3184-delay-minutes-by-operator-and-cause-periodic/) Delay minutes by operator and cause (periodic) | Apr 2019 onwards | Delay attribution |
| [3114a](https://dataportal.orr.gov.uk/statistics/performance/passenger-rail-performance/table-3114a-public-performance-measure-by-operator-and-sector-periodic/) PPM by operator and sector (periodic) | Apr 2019 onwards | Dashboard |
| [3157a](https://dataportal.orr.gov.uk/statistics/performance/passenger-rail-performance/table-3157a-days-of-severe-disruption-great-britain-periodic/) Days of severe disruption (periodic) | Apr 2019 onwards | Context for cancellations |
| [3103](https://dataportal.orr.gov.uk/media/1811/table-3103-historic-passenger-trains-planned-ppm-and-casl-quarterly-by-operator.ods) Historic trains planned, PPM and CaSL by operator (quarterly ODS) | Apr 1997 to Mar 2026 | Long-run trend |

## Project structure
```
src/download.py      # saves the ORR table pages (data embedded as HTML tables) and the historic ODS to data/raw/ (git-ignored)
src/clean.py         # parses tables, decodes rail periods, builds tidy CSVs incl. a trains-planned-weighted national PPM since 1997
src/analysis.py      # trends, seasonality, operator league, cancellations, delay attribution, COVID/dispute windows, SQL, charts
app/streamlit_app.py # interactive dashboard (trends, operators, seasonality heatmap, cancellations, delay-cause sunburst)
charts/              # PNG outputs
data/processed/      # tidy CSVs + key_findings.json
```

## How to run
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
./run_pipeline.sh                      # download, clean, analyse (about 30 seconds)
streamlit run app/streamlit_app.py     # dashboard at http://localhost:8501
```

## Method notes and limitations
- The railway reports performance in 13 **four-week periods** per financial year (April to March). Dates in the CSVs and charts are approximate
  period mid-points, used only for plotting. Fiscal year and period number are the real keys.
- **On time** means arriving at a recorded station stop within 59 seconds of the timetable. **Time to 3** means within 3 minutes. **PPM** (the
  older measure) counts trains arriving at their destination within 5 minutes (10 for long-distance). The **cancellations score** counts a
  full cancellation as 1 and a part cancellation as 0.5.
- National PPM/CaSL before 2019 is calculated here as the trains-planned-weighted average of operator figures in ORR table 3103. ORR notes
  that this table is not refreshed for later revisions, so the figures can differ slightly from headline releases.
- Operator names follow ORR's current names. For example, "Elizabeth line" includes the earlier TfL Rail service. Operators change over time (franchise changes),
  so the long-run chart is national only.
- The COVID shading (23 Mar 2020 to 19 Jul 2021) and the June 2022 to March 2024 industrial-action window are context that I added. They are not fields
  in the data, and comparisons across them are descriptive, not causal.
- The current year (2026-27) is partial (6 periods) and ORR marks its latest figures as provisional.
