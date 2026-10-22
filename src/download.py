"""Download Office of Rail and Road (ORR) passenger rail performance tables into data/raw/.

Source: ORR data portal, Passenger rail performance statistics
https://dataportal.orr.gov.uk/statistics/performance/passenger-rail-performance/
Published under the Open Government Licence v3.0.

The periodic tables are published as HTML data tables on the portal (the page's own CSV/XLSX
buttons export that same table), so the page is saved and parsed in clean.py. The long-run
historic table is a published ODS spreadsheet.
"""
import pathlib, time, requests

RAW = pathlib.Path(__file__).resolve().parents[1] / "data" / "raw"
BASE = "https://dataportal.orr.gov.uk/statistics/performance/passenger-rail-performance/"
PAGES = {
    "3138_on_time_by_operator.html": "table-3138-train-punctuality-at-recorded-station-stops-by-operator-periodic/",
    "3124_cancellations_by_operator.html": "table-3124-trains-planned-and-cancellations-by-operator-periodic/",
    "3184_delay_minutes_by_cause.html": "table-3184-delay-minutes-by-operator-and-cause-periodic/",
    "3114a_ppm_by_operator.html": "table-3114a-public-performance-measure-by-operator-and-sector-periodic/",
    "3157a_severe_disruption_days.html": "table-3157a-days-of-severe-disruption-great-britain-periodic/",
}
FILES = {
    "3103_historic_ppm_casl_quarterly.ods":
        "https://dataportal.orr.gov.uk/media/1811/table-3103-historic-passenger-trains-planned-ppm-and-casl-quarterly-by-operator.ods",
}
HEADERS = {"User-Agent": "Mozilla/5.0 (portfolio project; ORR open data)"}

def fetch(url, out, min_bytes=20_000):
    for attempt in range(4):
        try:
            r = requests.get(url, headers=HEADERS, timeout=300)
            r.raise_for_status()
            if len(r.content) < min_bytes or (out.suffix == ".html" and b"</table>" not in r.content):
                raise requests.RequestException(f"incomplete response ({len(r.content)} bytes)")
            out.write_bytes(r.content); return
        except requests.RequestException as e:
            print("  retry after error:", e); time.sleep(5 * (attempt + 1))
    raise SystemExit(f"Failed to download {url}")

def main():
    RAW.mkdir(parents=True, exist_ok=True)
    for name, slug in PAGES.items():
        print("Downloading", BASE + slug); fetch(BASE + slug, RAW / name)
    for name, url in FILES.items():
        print("Downloading", url); fetch(url, RAW / name)
    print("Done:", sorted(p.name for p in RAW.iterdir()))

if __name__ == "__main__":
    main()
