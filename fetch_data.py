"""Fetch every public input that can be downloaded without an account.

Run:  python fetch_data.py data/

Fetched here: the BFRO report file, the later BFRO copy used in Supplement S2, the NAWAC
public list, the county table, the Foxon (2024) state table, county outlines (us-atlas),
Natural Earth layers, the ETOPO grid shipped with Basemap, the Forest Service county
forest estimates, and the Missouri and North Carolina agency records.

Not fetched here (see DATA.md):
  - IPUMS NHGIS land cover and census tables: registration and a no-redistribution license.
  - USDA Economic Research Service county education file: download by hand from ers.usda.gov.
  - iNaturalist records through GBIF: the cells listed in cells/INDEX.md call api.gbif.org.

Each step is independent. A step that fails prints its error and the script goes on, so
that one unreachable host does not stop the rest. Files already present are kept.
"""
import csv, gzip, io, json, os, sys, tarfile, time, urllib.parse, urllib.request

OUT = sys.argv[1] if len(sys.argv) > 1 else "data"
os.makedirs(OUT, exist_ok=True)
UA = {"User-Agent": "bigfoot-report-patterns (research archive)"}


def get(url, tries=3):
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180) as r:
                return r.read()
        except Exception:
            if k == tries - 1:
                raise
            time.sleep(3 * (k + 1))


def save(name, url):
    path = os.path.join(OUT, name)
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return path
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(get(url))
    return path


def step(label, fn):
    try:
        print(label + ":", fn())
    except Exception as e:  # keep going: one unreachable host should not stop the rest
        print(label + ": FAILED:", type(e).__name__, e)


def bfro():
    """The TidyTuesday copy (2022-09-13) of Timothy Renner's geocoded file."""
    raw = get("https://raw.githubusercontent.com/rfordatascience/tidytuesday/master/data/2022/2022-09-13/bigfoot.csv").decode("utf-8")
    with open(os.path.join(OUT, "bfro_reports_geocoded.csv"), "w", newline="") as f:
        f.write(raw)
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
    return "%d reports with coordinates" % len(rows)


def counties():
    """County outlines from the us-atlas npm package, converted from TopoJSON to GeoJSON."""
    path = os.path.join(OUT, "counties.geojson")
    if os.path.exists(path):
        return "kept"
    tgz = get("https://registry.npmjs.org/us-atlas/-/us-atlas-3.0.1.tgz")
    topo = json.load(tarfile.open(fileobj=io.BytesIO(tgz)).extractfile("package/counties-10m.json"))
    sx, sy = topo["transform"]["scale"]; tx, ty = topo["transform"]["translate"]
    arcs = []
    for a in topo["arcs"]:
        x = y = 0; pts = []
        for dx, dy in a:
            x += dx; y += dy; pts.append([x * sx + tx, y * sy + ty])
        arcs.append(pts)

    def ring(idx):
        out = []
        for i in idx:
            pts = arcs[i] if i >= 0 else arcs[~i][::-1]
            out.extend(pts if not out else pts[1:])
        return out

    feats = []
    for g in topo["objects"]["counties"]["geometries"]:
        if g["type"] == "Polygon":
            geom = {"type": "Polygon", "coordinates": [ring(r) for r in g["arcs"]]}
        else:
            geom = {"type": "MultiPolygon", "coordinates": [[ring(r) for r in p] for p in g["arcs"]]}
        feats.append({"type": "Feature", "id": g["id"], "properties": g.get("properties", {}), "geometry": geom})
    json.dump({"type": "FeatureCollection", "features": feats}, open(path, "w"))
    return "%d county outlines" % len(feats)


def arcgis(layer_url, name, where="1=1"):
    """Page through one ArcGIS map service layer and save its attribute table as CSV."""
    path = os.path.join(OUT, name)
    if os.path.exists(path):
        return "kept"
    rows, offset = [], 0
    while True:
        q = urllib.parse.urlencode({"where": where, "outFields": "*", "returnGeometry": "false", "f": "json",
                                    "resultOffset": offset, "resultRecordCount": 1000, "orderByFields": "OBJECTID"})
        d = json.loads(get(layer_url + "/query?" + q))
        if "error" in d:
            raise RuntimeError(d["error"])
        feats = d.get("features", [])
        rows += [f["attributes"] for f in feats]
        if len(feats) < 1000 and not d.get("exceededTransferLimit"):
            break
        offset += len(feats)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=sorted({k for r in rows for k in r})); w.writeheader(); w.writerows(rows)
    return "%d rows" % len(rows)


NE = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/"
NE_FILES = ["ne_10m_roads", "ne_10m_rivers_lake_centerlines", "ne_10m_rivers_north_america", "ne_10m_lakes",
            "ne_10m_lakes_north_america", "ne_10m_populated_places_simple", "ne_50m_admin_1_states_provinces"]
BM = "https://raw.githubusercontent.com/matplotlib/basemap/develop/doc/examples/"
FIA = "https://apps.fs.usda.gov/arcx/rest/services/EDW/EDW_FIALndcvCntyEst_01/MapServer/"
FIA_YEARS = {0: 2017, 1: 2016, 2: 2015, 3: 2018, 4: 2019}
MO = "https://gisblue.mdc.mo.gov/arcgis/rest/services/Terrestrial/MO_Mountain_Lion_Sightings/MapServer/0"

step("1. BFRO geocoded reports", bfro)
step("2. Later BFRO copy (Supplement S2)", lambda: save("bfro_later/bfro_reports_geocoded.csv", "https://raw.githubusercontent.com/soderquista/bigfoot-sightings/main/bfro_reports_geocoded.csv"))
step("3. NAWAC public report list (read it, do not republish it)", lambda: save("nawac_data.html", "https://reports.woodape.org/data"))
step("4. County table", lambda: save("us-counties.csv", "https://raw.githubusercontent.com/datasets/us-counties/main/data/us-counties.csv"))
step("5. Foxon (2024) state table", lambda: save("foxon_Data.xlsx", "https://raw.githubusercontent.com/FloeFoxon/Bigfoot-If-Its-There-Could-It-Be-A-Bear/main/Data.xlsx"))
step("6. County outlines (us-atlas 3.0.1)", counties)
for n in NE_FILES:
    step("7. Natural Earth " + n, lambda n=n: save("natural_earth/%s.geojson" % n, NE + n + ".geojson"))
for n in ["etopo20data.gz", "etopo20lons.gz", "etopo20lats.gz"]:
    step("8. ETOPO grid " + n, lambda n=n: save("etopo/" + n, BM + n))
for layer, year in FIA_YEARS.items():
    step("9. Forest Service county forest estimates, %d" % year, lambda layer=layer, year=year: arcgis(FIA + str(layer), "forest/fia_layer%d_%d.csv" % (layer, year)))
step("10. Missouri confirmed mountain lion records", lambda: arcgis(MO, "agency/mo_mountain_lion_confirmed.csv"))
for k in (5269, 5270, 5271, 5272, 5280):
    step("11. North Carolina bear harvest table %d" % k, lambda k=k: save("agency/nc_%d.pdf" % k, "https://www.ncwildlife.gov/media/%d/download" % k))
def gap_range():
    meta = json.loads(get("https://www.sciencebase.gov/catalog/item/59f5e250e4b063d5d307dde5?format=json"))
    url = next(x["url"] for x in meta["files"] if x["name"].endswith("Range_2001v1.zip"))
    return save("gap/mABBEx_CONUS_Range_2001v1.zip", url)


step("12. USGS GAP black bear range (unzip before use)", gap_range)
step("13. Annual NLCD 2021 land cover raster, 1.4 GB (unzip before use)", lambda: save("nlcd/Annual_NLCD_LndCov_2021_CU_C1V1.zip", "https://www.mrlc.gov/downloads/sciweb1/shared/mrlc/data-bundles/Annual_NLCD_LndCov_2021_CU_C1V1.zip"))
print("Done. See DATA.md for the three inputs that are not fetched here.")
