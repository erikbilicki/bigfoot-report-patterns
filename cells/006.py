# Rerun clusters with a local burst test and non-chaining hotspots; check Minnesota
# status: succeeded | started: 2026-12-30T23:51:30.169Z

import subprocess, sys, os, json, pandas as pd
wd = os.environ.get('CS_WORKDIR','.'); sp = os.path.join(wd,'.cache','find_clusters.py')
s = open(sp).read()
def rep(a,b):
    global s
    assert s.count(a)==1, a[:50]; s = s.replace(a,b)
rep('HOT_KM, HOT_MIN = 20, 10                 # hotspot: 10+ reports chained within 20 km, any dates',
    'HOT_KM, HOT_MIN = 15, 8                  # hotspot: 8+ reports within 15 km of one centre, any dates')
rep('''null_knox, null_max = [], []
for _ in range(NPERM):                   # shuffle dates over fixed places: keeps where people report, breaks when
    tp = rng.permutation(t)
    lp, kp = bursts(tp)
    null_knox.append(kp)
    null_max.append(int(pd.Series(lp[lp >= 0]).value_counts().max()) if (lp >= 0).any() else 0)
null_knox, null_max = np.array(null_knox), np.array(null_max)
knox_p = (1 + (null_knox >= knox).sum()) / (NPERM + 1)
size95 = float(np.quantile(null_max, 0.95))
''','''sizes = pd.Series(lab[lab >= 0]).value_counts()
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
''')
rep('''sizes = pd.Series(lab[lab >= 0]).value_counts()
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
    rows.append(r)''','''for k, (cid, n) in enumerate(sizes.items(), 1):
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
    rows.append(r)''')
rep(''' {"label": "Burst size by chance", "value": "Largest burst under shuffled dates: median %d, 95th percentile %.0f" % (np.median(null_max), size95)},
''',''' {"label": "Burst test", "value": "For each burst: reports in its date span within its %d km footprint, against the busiest span of the same length under shuffled dates; q is the Benjamini-Hochberg value across %d bursts" % (KM, len(sizes))},
''')
rep('''print("bursts", len(sizes), "reports in bursts", int((lab >= 0).sum()), "| hotspots", int((hs >= HOT_MIN).sum()), "sizes", hs.head(8).tolist())''',
    '''print("bursts", len(sizes), "reports in bursts", int((lab >= 0).sum()), "| stand out", sum(v < 0.10 for v in q.values()), "| hotspots", len(hot))
mn = np.where(d.state.values == "Minnesota")[0]
best = max(mn, key=lambda i: len(nb[i]))
print("Minnesota: reports", len(mn), "| most within %d km of one report:" % HOT_KM, len(nb[best]), "near", d.county[best], "| within 30 km:", max(len(tree.query_ball_point(xyz[i], chord(30))) for i in mn))''')
open(sp,'w').write(s)
r = subprocess.run([sys.executable, sp, '/home/claude/build/bfro_sightings.csv', 'clusters.json'], capture_output=True, text=True)
print(r.stdout, r.stderr[-1500:])
c = pd.DataFrame(json.load(open('clusters.json'))['rows']); pd.set_option('display.width',250); pd.set_option('display.max_columns',25)
b = c[c.kind=='burst'].sort_values(['q','local_p'])
print(b.head(14)[['id','reports','place','first','last','class_a_pct','in_window','area_reports','local_p','q','reading','miles_from_remer']].to_string(index=False))
h = c[c.kind=='hotspot']
print(h.head(14)[['id','reports','place','first','last','years_active','class_a_pct','radius_mi','miles_from_remer']].to_string(index=False))
print(c.sort_values('miles_from_remer').head(4)[['id','kind','reports','place','first','last','miles_from_remer']].to_string(index=False))
print(len(b), len(h), b.reading.value_counts().to_dict())

