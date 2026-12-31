"""Fetch the public inputs that can be downloaded without an account.

Run:  python fetch_data.py data/

Not fetched here (see DATA.md): IPUMS NHGIS land cover and census tables (registration
and a no-redistribution license), the Forest Service county forest estimates (map
service), Natural Earth layers and the ETOPO grid shipped with Basemap.
"""
import csv, io, os, sys, time, urllib.request

OUT = sys.argv[1] if len(sys.argv) > 1 else "data"
os.makedirs(OUT, exist_ok=True)

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "bigfoot-report-patterns (research archive)"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()

# 1. BFRO geocoded reports: the TidyTuesday copy (2022-09-13) of Timothy Renner's file.
raw = get("https://raw.githubusercontent.com/rfordatascience/tidytuesday/master/data/2022/2022-09-13/bigfoot.csv").decode("utf-8")
rows = []
for r in csv.DictReader(io.StringIO(raw)):
    if not r.get("latitude") or not r.get("longitude") or r["latitude"] == "NA":
        continue
    date = "" if r.get("date") in (None, "NA") else r["date"]
    rows.append({
        "report": r["number"].split(".")[0], "lat": r["latitude"], "lon": r["longitude"], "date": date,
        "year": date[:4], "season": r.get("season", ""), "cls": (r.get("classification") or "").replace("Class ", ""),
        "state": r.get("state", ""), "county": r.get("county", ""), "title": r.get("title", ""),
    })
with open(os.path.join(OUT, "bfro_sightings.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print("BFRO reports with coordinates:", len(rows))

# 2. NAWAC public report list (one HTML table). Read it, do not republish it.
open(os.path.join(OUT, "nawac_data.html"), "wb").write(get("https://reports.woodape.org/data"))
print("NAWAC page saved")

# 3. County table and the state table of Foxon (2024).
open(os.path.join(OUT, "us-counties.csv"), "wb").write(get("https://raw.githubusercontent.com/datasets/us-counties/main/data/us-counties.csv"))
open(os.path.join(OUT, "foxon_Data.xlsx"), "wb").write(get("https://raw.githubusercontent.com/FloeFoxon/Bigfoot-If-Its-There-Could-It-Be-A-Bear/main/Data.xlsx"))
print("county table and Foxon state table saved")

# 4. iNaturalist research-grade records through GBIF: see cells/ (the cells that call
#    api.gbif.org) for county counts by species and for dated black bear and cougar records.
