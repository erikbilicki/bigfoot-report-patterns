# Run the space-time cluster analysis with permutation tests and write the cluster table
# status: succeeded | started: 2026-12-30T23:50:53.575Z

import subprocess, sys, os, json
script = r'''
# find_clusters.py: bursts and long-running hotspots in geocoded BFRO reports
import json, sys
import numpy as np, pandas as pd
from scipy.spatial import cKDTree
reports_path, out_path = sys.argv[1:3]
KM, DAYS, MINPTS = 30, 365, 4            # burst: 4+ reports within 30 km and one year of each other
HOT_KM, HOT_MIN = 20, 10                 # hotspot: 10+ reports chained within 20 km, any dates
NPERM, SEED = 999, 20261230
REMER = (47.0569, -93.9125)
R = 6371.0
bf = pd.read_csv(reports_path)
d = bf[bf.year >= 1970].reset_index(drop=True)
lat, lon = np.radians(d.lat.values), np.radians(d.lon.values)
xyz = np.c_[np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)]
t = pd.to_datetime(d.date).map(pd.Timestamp.toordinal).values.astype(float)
tree = cKDTree(xyz)
chord = lambda km: 2 * np.sin(km / (2 * R))
P = tree.query_pairs(chord(KM), output_type="ndarray")

def components(n, edges, core):
    parent = np.arange(n)
    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    for a, b in edges[core[edges[:, 0]] & core[edges[:, 1]]]:
        ra, rb = find(a), find(b)
        if ra != rb: parent[ra] = rb
    lab = np.full(n, -1)
    for i in np.where(core)[0]: lab[i] = find(i)
    for a, b in edges:
        if core[a] and not core[b] and lab[b] < 0: lab[b] = lab[a]
        if core[b] and not core[a] and lab[a] < 0: lab[a] = lab[b]
    return lab

def bursts(tt):
    e = P[np.abs(tt[P[:, 0]] - tt[P[:, 1]]) <= DAYS]
    core = (np.bincount(e.ravel(), minlength=len(tt)) + 1) >= MINPTS
    return components(len(tt), e, core), len(e)

lab, knox = bursts(t)
rng = np.random.default_rng(SEED)
null_knox, null_max = [], []
for _ in range(NPERM):                   # shuffle dates over fixed places: keeps where people report, breaks when
    tp = rng.permutation(t)
    lp, kp = bursts(tp)
    null_knox.append(kp)
    null_max.append(int(pd.Series(lp[lp >= 0]).value_counts().max()) if (lp >= 0).any() else 0)
null_knox, null_max = np.array(null_knox), np.array(null_max)
knox_p = (1 + (null_knox >= knox).sum()) / (NPERM + 1)
size95 = float(np.quantile(null_max, 0.95))

def hav(lat1, lon1, lat2, lon2):
    p1, p2 = np.radians(lat1), np.radians(lat2)
    a = np.sin((p2 - p1) / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(np.radians(lon2 - lon1) / 2) ** 2
    return 2 * R * np.arcsin(np.sqrt(a))

def describe(idx, kind, k):
    g = d.loc[idx]
    clat, clon = float(g.lat.mean()), float(g.lon.mean())
    top = g.groupby(["county", "state"]).size().sort_values(ascending=False).index[0]
    return {"id": "%s-%02d" % (kind[0], k), "kind": kind, "reports": int(len(g)),
            "place": "%s, %s" % top, "state": top[1],
            "first": str(g.date.min()), "last": str(g.date.max()),
            "years_active": int(g.year.nunique()),
            "class_a_pct": int(round(100 * (g.cls == "A").mean())),
            "lat": round(clat, 3), "lon": round(clon, 3),
            "radius_mi": round(float(hav(clat, clon, g.lat.values, g.lon.values).max()) * 0.621371, 1),
            "miles_from_remer": int(round(float(hav(REMER[0], REMER[1], clat, clon)) * 0.621371))}

rows = []
sizes = pd.Series(lab[lab >= 0]).value_counts()
for k, (cid, n) in enumerate(sizes.items(), 1):
    r = describe(np.where(lab == cid)[0], "burst", k)
    r["beats_chance"] = bool(n > size95)
    rows.append(r)
PH = tree.query_pairs(chord(HOT_KM), output_type="ndarray")
hl = components(len(d), PH, (np.bincount(PH.ravel(), minlength=len(d)) + 1) >= 3)
hs = pd.Series(hl[hl >= 0]).value_counts()
for k, (cid, n) in enumerate(hs[hs >= HOT_MIN].items(), 1):
    r = describe(np.where(hl == cid)[0], "hotspot", k)
    r["beats_chance"] = None
    rows.append(r)
meta = [
 {"label": "find_clusters.py", "value": open(__file__).read(), "type": "code", "lang": "python"},
 {"label": "Input", "value": "bfro_sightings.csv, %d geocoded reports with a sighting year from 1970" % len(d)},
 {"label": "Knox test", "value": "%d report pairs within %d km and %d days; shuffled dates gave a mean of %.0f (max %d); p = %.3f from %d shuffles" % (knox, KM, DAYS, null_knox.mean(), null_knox.max(), knox_p, NPERM)},
 {"label": "Burst size by chance", "value": "Largest burst under shuffled dates: median %d, 95th percentile %.0f" % (np.median(null_max), size95)},
]
json.dump({"rows": rows, "meta": meta}, open(out_path, "w"), allow_nan=False)
print(meta[2]["value"]); print(meta[3]["value"])
print("bursts", len(sizes), "reports in bursts", int((lab >= 0).sum()), "| hotspots", int((hs >= HOT_MIN).sum()), "sizes", hs.head(8).tolist())
'''
wd = os.environ.get('CS_WORKDIR','.'); os.makedirs(os.path.join(wd,'.cache'), exist_ok=True)
sp = os.path.join(wd,'.cache','find_clusters.py'); open(sp,'w').write(script.lstrip('\n'))
r = subprocess.run([sys.executable, sp, '/home/claude/build/bfro_sightings.csv', 'clusters.json'], capture_output=True, text=True)
print(r.stdout, r.stderr[-1500:])
import pandas as pd
c = pd.DataFrame(json.load(open('clusters.json'))['rows']); pd.set_option('display.width',250); pd.set_option('display.max_columns',20)
print(os.path.abspath('clusters.json'))
print(c[c.kind=='burst'].head(14).drop(columns=['lat','lon','kind']).to_string(index=False))
print(c[c.kind=='hotspot'].head(14).drop(columns=['lat','lon','kind','beats_chance']).to_string(index=False))
print(c.sort_values('miles_from_remer').head(6)[['id','kind','reports','place','first','last','miles_from_remer']].to_string(index=False))
print(c.groupby('kind').beats_chance.sum(), c.groupby('kind').size())

