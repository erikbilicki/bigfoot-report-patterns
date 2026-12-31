# Count BFRO reports inside Census tribal area boundaries and write the tribal lands table
# status: succeeded | started: 2026-12-31T00:00:16.473Z

import subprocess, sys, os, json
script = r'''
# tribal_lands.py: BFRO reports that fall inside present-day Census tribal area boundaries
import json, sys
import numpy as np, pandas as pd
from matplotlib.path import Path
areas_path, reports_path, out_path = sys.argv[1:4]
REMER = (47.0569, -93.9125)
KIND = {"G2100": "Reservation or trust land", "G2140": "Oklahoma tribal statistical area"}
g = json.load(open(areas_path))
bf = pd.read_csv(reports_path)
pts = np.c_[bf.lon.values, bf.lat.values]

def hav_mi(lat1, lon1, lat2, lon2):
    p1, p2 = np.radians(lat1), np.radians(lat2)
    a = np.sin((p2 - p1) / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(np.radians(lon2 - lon1) / 2) ** 2
    return 3958.8 * 2 * np.arcsin(np.sqrt(a))

def polys(geom):
    return [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]

def inside(geom, xy):
    hit = np.zeros(len(xy), bool)
    for poly in polys(geom):
        ring = np.asarray(poly[0])
        lo, hi = ring.min(0), ring.max(0)
        cand = np.where((xy[:, 0] >= lo[0]) & (xy[:, 0] <= hi[0]) & (xy[:, 1] >= lo[1]) & (xy[:, 1] <= hi[1]))[0]
        if not len(cand): continue
        ok = Path(ring).contains_points(xy[cand])
        for hole in poly[1:]:
            ok &= ~Path(np.asarray(hole)).contains_points(xy[cand])
        hit[cand[ok]] = True
    return hit

rows, remer_in = [], []
for f in g["features"]:
    p = f["properties"]
    if p["MTFCC"] not in KIND: continue
    if p["MTFCC"] == "G2100" and not p["AIANNHCE"].isdigit(): continue
    if p["MTFCC"] == "G2100" and int(p["AIANNHCE"]) >= 5000: continue      # federal entities only
    allpts = np.vstack([np.asarray(poly[0]) for poly in polys(f["geometry"])])
    lo, hi = allpts.min(0), allpts.max(0)
    if lo[1] < 24 or hi[1] > 50 or lo[0] < -125.5: continue                # lower 48 only
    clon, clat = float((lo[0] + hi[0]) / 2), float((lo[1] + hi[1]) / 2)
    hit = inside(f["geometry"], pts)
    if inside(f["geometry"], np.array([[REMER[1], REMER[0]]]))[0]: remer_in.append(p["NAMELSAD"])
    sub = bf[hit]
    miles = float(hav_mi(REMER[0], REMER[1], clat, clon))
    if not len(sub) and miles > 150: continue
    sq_mi = p["ALAND"] / 2.589988e6
    rows.append({"id": p["GEOID"], "name": p["NAMELSAD"], "kind": KIND[p["MTFCC"]],
                 "reports": int(len(sub)),
                 "class_a_pct": int(round(100 * (sub.cls == "A").mean())) if len(sub) else None,
                 "first_year": int(sub.year.min()) if len(sub) else None,
                 "last_year": int(sub.year.max()) if len(sub) else None,
                 "land_sq_mi": int(round(sq_mi)),
                 "per_1000_sq_mi": round(1000 * len(sub) / sq_mi, 1) if sq_mi >= 50 else None,
                 "states": ", ".join(sorted(sub.state.unique())) if len(sub) else "",
                 "lat": round(clat, 3), "lon": round(clon, 3),
                 "radius_mi": round(float(hav_mi(clat, clon, hi[1], hi[0])), 1),
                 "miles_from_remer": int(round(miles))})
rows.sort(key=lambda r: (-r["reports"], r["miles_from_remer"]))
res = sum(r["reports"] for r in rows if r["kind"] == KIND["G2100"])
otsa = sum(r["reports"] for r in rows if r["kind"] == KIND["G2140"])
meta = [
 {"label": "tribal_lands.py", "value": open(__file__).read(), "type": "code", "lang": "python"},
 {"label": "Inputs", "value": "Census 2022 cartographic boundary file for American Indian areas (1:500,000), as published in github.com/uscensusbureau/citysdk; bfro_sightings.csv, %d geocoded reports" % len(bf)},
 {"label": "Totals", "value": "%d reports inside federal reservation or trust land boundaries; %d inside Oklahoma tribal statistical areas" % (res, otsa)},
 {"label": "Remer", "value": "Remer's coordinates fall inside: %s" % (", ".join(remer_in) or "no listed area")},
]
json.dump({"rows": rows, "meta": meta}, open(out_path, "w"), allow_nan=False)
print(meta[2]["value"]); print(meta[3]["value"]); print(len(rows), "rows;", len(bf), "reports")
'''
wd = os.environ.get('CS_WORKDIR','.'); os.makedirs(os.path.join(wd,'.cache'), exist_ok=True)
sp = os.path.join(wd,'.cache','tribal_lands.py'); open(sp,'w').write(script.lstrip('\n'))
r = subprocess.run([sys.executable, sp, '/home/claude/tribal_data/aiannh_2022.json', '/home/claude/build/bfro_sightings.csv', 'tribal_lands.json'], capture_output=True, text=True)
print(r.stdout, r.stderr[-1500:])
import pandas as pd
t = pd.DataFrame(json.load(open('tribal_lands.json'))['rows']); pd.set_option('display.width',250); pd.set_option('display.max_columns',20)
print(t.head(16).drop(columns=['id','lat','lon','radius_mi']).to_string(index=False))
print(t.sort_values('miles_from_remer').head(12)[['name','reports','first_year','last_year','land_sq_mi','miles_from_remer']].to_string(index=False))
print(t.kind.value_counts().to_dict(), int((t.reports>0).sum()))

