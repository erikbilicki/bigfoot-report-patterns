# find_clusters.py: bursts and long-running hotspots in geocoded BFRO reports
import json, sys
import numpy as np, pandas as pd
from scipy.spatial import cKDTree
reports_path, out_path = sys.argv[1:3]
KM, DAYS, MINPTS = 30, 365, 4            # burst: 4+ reports within 30 km and one year of each other
HOT_KM, HOT_MIN = 15, 8                  # hotspot: 8+ reports within 15 km of one centre, any dates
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
sizes = pd.Series(lab[lab >= 0]).value_counts()
def window_max(tt, L):                   # most reports in any window of L days
    tt = np.sort(tt)
    return int((np.searchsorted(tt, tt + L, side="right") - np.arange(len(tt))).max())
foot = {}                                # footprint: every report within KM of a burst member, any date
for cid in sizes.index:
    m = np.where(lab == cid)[0]
    near = np.unique(np.concatenate(tree.query_ball_point(xyz[m], chord(KM))))
    L = max(float(t[m].max() - t[m].min()), 1.0)
    foot[cid] = (near, L, window_max(t[near], L), np.zeros(NPERM, int))
null_knox = []
for j in range(NPERM):                   # shuffle dates over fixed places: keeps where people report, breaks when
    tp = rng.permutation(t)
    null_knox.append(int((np.abs(tp[P[:, 0]] - tp[P[:, 1]]) <= DAYS).sum()))
    for cid, (near, L, k, nul) in foot.items():
        nul[j] = window_max(tp[near], L)
null_knox = np.array(null_knox)
knox_p = (1 + (null_knox >= knox).sum()) / (NPERM + 1)
local_p = {cid: (1 + (nul >= k).sum()) / (NPERM + 1) for cid, (near, L, k, nul) in foot.items()}
order = sorted(local_p, key=local_p.get)   # Benjamini-Hochberg across bursts
q, prev = {}, 1.0
for rank in range(len(order), 0, -1):
    prev = min(prev, local_p[order[rank - 1]] * len(order) / rank); q[order[rank - 1]] = prev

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
for k, (cid, n) in enumerate(sizes.items(), 1):
    r = describe(np.where(lab == cid)[0], "burst", k)
    r["in_window"] = int(foot[cid][2]); r["area_reports"] = int(len(foot[cid][0]))
    r["local_p"] = round(float(local_p[cid]), 3); r["q"] = round(float(q[cid]), 3)
    r["reading"] = "stands out" if q[cid] < 0.10 else "could be chance"
    rows.append(r)
free = np.ones(len(d), bool); hot = []    # greedy fixed-radius hotspots, so dense regions cannot chain together
nb = tree.query_ball_point(xyz, chord(HOT_KM))
while True:
    cnt = np.array([free[i] and int(free[nb[i]].sum()) or 0 for i in range(len(d))])
    c = int(cnt.argmax())
    if cnt[c] < HOT_MIN: break
    m = np.array([i for i in nb[c] if free[i]]); free[m] = False; hot.append(m)
for k, m in enumerate(hot, 1):
    r = describe(m, "hotspot", k)
    r.update({"in_window": None, "area_reports": None, "local_p": None, "q": None,
              "reading": "%d separate years" % r["years_active"]})
    rows.append(r)
meta = [
 {"label": "find_clusters.py", "value": open(__file__).read(), "type": "code", "lang": "python"},
 {"label": "Input", "value": "bfro_sightings.csv, %d geocoded reports with a sighting year from 1970" % len(d)},
 {"label": "Knox test", "value": "%d report pairs within %d km and %d days; shuffled dates gave a mean of %.0f (max %d); p = %.3f from %d shuffles" % (knox, KM, DAYS, null_knox.mean(), null_knox.max(), knox_p, NPERM)},
 {"label": "Burst test", "value": "For each burst: reports in its date span within its %d km footprint, against the busiest span of the same length under shuffled dates; q is the Benjamini-Hochberg value across %d bursts" % (KM, len(sizes))},
]
json.dump({"rows": rows, "meta": meta}, open(out_path, "w"), allow_nan=False)
print(meta[2]["value"]); print(meta[3]["value"])
print("bursts", len(sizes), "reports in bursts", int((lab >= 0).sum()), "| stand out", sum(v < 0.10 for v in q.values()), "| hotspots", len(hot))
mn = np.where(d.state.values == "Minnesota")[0]
best = max(mn, key=lambda i: len(nb[i]))
print("Minnesota: reports", len(mn), "| most within %d km of one report:" % HOT_KM, len(nb[best]), "near", d.county[best], "| within 30 km:", max(len(tree.query_ball_point(xyz[i], chord(30))) for i in mn))
