# Compare report locations with random same-state points on elevation, relief, and distance to water, roads and cities
# status: succeeded | started: 2026-12-31T01:17:27.265Z

import os, subprocess, sys
wd_ = os.environ.get('CS_WORKDIR', '.'); os.makedirs(os.path.join(wd_, '.cache'), exist_ok=True)
sp = os.path.join(wd_, '.cache', 'habitat_tests.py')
open(sp, 'w').write(r'''
import json, re, sys, gzip, numpy as np, pandas as pd
from scipy.spatial import cKDTree
from scipy.ndimage import map_coordinates, maximum_filter, minimum_filter
from matplotlib.path import Path
import statsmodels.api as sm
rng = np.random.default_rng(23)
T = '/home/claude/terrain_data/'; CACHE = sys.argv[2]
FIPS = {'Alabama':'01','Arizona':'04','Arkansas':'05','California':'06','Colorado':'08','Connecticut':'09','Delaware':'10','Florida':'12','Georgia':'13','Idaho':'16','Illinois':'17','Indiana':'18','Iowa':'19','Kansas':'20','Kentucky':'21','Louisiana':'22','Maine':'23','Maryland':'24','Massachusetts':'25','Michigan':'26','Minnesota':'27','Mississippi':'28','Missouri':'29','Montana':'30','Nebraska':'31','Nevada':'32','New Hampshire':'33','New Jersey':'34','New Mexico':'35','New York':'36','North Carolina':'37','North Dakota':'38','Ohio':'39','Oklahoma':'40','Oregon':'41','Pennsylvania':'42','Rhode Island':'44','South Carolina':'45','South Dakota':'46','Tennessee':'47','Texas':'48','Utah':'49','Vermont':'50','Virginia':'51','Washington':'53','West Virginia':'54','Wisconsin':'55','Wyoming':'56'}
# ---- reports
b = pd.read_csv('/home/claude/build/bfro_sightings.csv'); b = b[(b.year >= 1970) & (b.year <= 2021) & b.state.isin(FIPS)].copy()
b = b[(b.lat.between(24, 50)) & (b.lon.between(-125, -66))]
nw = pd.DataFrame(json.load(open('/home/claude/results/nawac_history.json'))['rows']); nw = nw[(nw.precision == 'exact') & nw.state.isin(FIPS)]
# ---- random control points, five per report, in the same state
gj = json.load(open('/home/claude/nawac/counties.geojson')); bystate = {}
for f in gj['features']:
    polys = [f['geometry']['coordinates']] if f['geometry']['type'] == 'Polygon' else f['geometry']['coordinates']
    for p in polys:
        r = np.asarray(p[0]); a = 0.5 * abs(np.dot(r[:-1, 0], r[1:, 1]) - np.dot(r[1:, 0], r[:-1, 1]))
        bystate.setdefault(f['id'][:2], []).append((r, a))
def sample(fips, k):
    rings = bystate[fips]; w = np.array([a for _, a in rings]); w = w / w.sum(); out = []
    while len(out) < k:
        r = rings[rng.choice(len(rings), p=w)][0]; lo, hi = r.min(0), r.max(0)
        pts = rng.uniform(lo, hi, size=(8, 2)); ok = Path(r).contains_points(pts)
        if ok.any(): out.append(pts[ok][0])
    return np.array(out)
def controls(df, per=5):
    parts = []
    for s, n in df.state.value_counts().items():
        p = sample(FIPS[s], per * n); parts.append(pd.DataFrame({'state': s, 'lon': p[:, 0], 'lat': p[:, 1]}))
    return pd.concat(parts, ignore_index=True)
# ---- layers
def xyz(lon, lat):
    lon, lat = np.radians(lon), np.radians(lat); return np.c_[np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)]
def lines(path, keep=lambda p: True, step=0.02):
    pts = []
    for f in json.load(open(path))['features']:
        g = f['geometry']
        if g is None or not keep(f['properties']): continue
        t = g['type']; c = g['coordinates']
        segs = [c] if t == 'LineString' else c if t in ('MultiLineString', 'Polygon') else [r for p in c for r in p] if t == 'MultiPolygon' else []
        for s in segs:
            s = np.asarray(s, float)[:, :2]
            if len(s) < 2 or s[:, 0].max() < -128 or s[:, 0].min() > -62 or s[:, 1].max() < 22 or s[:, 1].min() > 53: continue
            d = np.hypot(*np.diff(s, axis=0).T); n = np.maximum(1, np.ceil(d / step)).astype(int)
            for (a, e, k) in zip(s[:-1], s[1:], n): pts.append(a + (e - a) * np.linspace(0, 1, k, endpoint=False)[:, None])
            pts.append(s[-1:])
    p = np.vstack(pts); p = p[(p[:, 0] > -128) & (p[:, 0] < -62) & (p[:, 1] > 22) & (p[:, 1] < 53)]
    return cKDTree(xyz(p[:, 0], p[:, 1])), len(p)
G = T + 'ne/geojson/'
water = [lines(G + f) for f in ['ne_10m_rivers_lake_centerlines.geojson', 'ne_10m_rivers_north_america.geojson', 'ne_10m_lakes.geojson', 'ne_10m_lakes_north_america.geojson']]
roads, nroad = lines(G + 'ne_10m_roads.geojson')
pp = json.load(open(G + 'ne_10m_populated_places_simple.geojson'))['features']
cp = np.array([f['geometry']['coordinates'][:2] for f in pp if (f['properties'].get('pop_max') or 0) >= 50000]); cities = cKDTree(xyz(cp[:, 0], cp[:, 1]))
print('layer points: water', [n for _, n in water], 'roads', nroad, 'cities of 50,000+', len(cp))
lats = np.loadtxt(gzip.open(T + 'bm/doc/examples/etopo20lats.gz')); lons = np.loadtxt(gzip.open(T + 'bm/doc/examples/etopo20lons.gz')); topo = np.loadtxt(gzip.open(T + 'bm/doc/examples/etopo20data.gz'))
relief = maximum_filter(topo, 3) - minimum_filter(topo, 3)
def grid(a, lon, lat):
    lo = np.where(lon < lons[0], lon + 360, lon); x = (lo - lons[0]) / (lons[1] - lons[0]); y = (lat - lats[0]) / (lats[1] - lats[0])
    return map_coordinates(a, [y, x], order=1, mode='nearest')
miles = lambda chord: 3958.8 * 2 * np.arcsin(np.clip(chord / 2, 0, 1))
def feats(df):
    q = xyz(df.lon.values, df.lat.values); d = df.copy()
    d['elev'] = np.clip(grid(topo, df.lon.values, df.lat.values), 0, None) * 3.28084
    d['relief'] = grid(relief, df.lon.values, df.lat.values) * 3.28084
    d['water'] = miles(np.min([t.query(q)[0] for t, _ in water], axis=0)); d['road'] = miles(roads.query(q)[0]); d['city'] = miles(cities.query(q)[0])
    return d
VARS = [('elev', 'Elevation, feet'), ('relief', 'Local relief, feet'), ('water', 'Miles to a mapped river or lake'), ('road', 'Miles to a mapped major road'), ('city', 'Miles to a city of 50,000+')]
rows = []
def add(group, label, value, expected, n, p, reading, k):
    rows.append(dict(id='%s-%02d' % (re.sub(r'[^a-z]+', '-', group.lower())[:16], k), group=group, label=label, value=round(float(value), 3),
                     expected=None if expected is None else round(float(expected), 3), n=int(n), p=None if p is None else float(p), reading=reading))
def run(cases, tag, k0):
    ca = feats(cases[['state', 'lon', 'lat']]); co = feats(controls(cases)); ca['y'] = 1; co['y'] = 0; d = pd.concat([ca, co], ignore_index=True)
    X = pd.DataFrame({v: (np.log1p(d[v]) - np.log1p(d[v]).mean()) / np.log1p(d[v]).std() for v, _ in VARS})
    X = pd.concat([X, pd.get_dummies(d.state, drop_first=True, dtype=float)], axis=1); X = sm.add_constant(X)
    m = sm.Logit(d.y, X).fit(disp=0, maxiter=200); ci = m.conf_int()
    print(tag, 'cases', len(ca), 'controls', len(co), 'converged', m.mle_retvals['converged'])
    for k, (v, name) in enumerate(VARS, k0):
        print('  %-34s median %8.1f vs %8.1f | odds per SD %.2f (%.2f to %.2f) p %.2g' % (name, ca[v].median(), co[v].median(), np.exp(m.params[v]), np.exp(ci.loc[v, 0]), np.exp(ci.loc[v, 1]), m.pvalues[v]))
        add('Habitat: %s against random points' % tag, name, ca[v].median(), co[v].median(), len(ca), None, 'Median for reports; expected column is the median for five random points per report in the same state', k)
        add('Habitat: %s, adjusted odds' % tag, name, np.exp(m.params[v]), 1, len(ca), m.pvalues[v],
            'Odds of a report per one standard deviation more of this factor (log scale), other factors and state held fixed; 95%% interval %.2f to %.2f' % (np.exp(ci.loc[v, 0]), np.exp(ci.loc[v, 1])), k)
    return d
d = run(b, 'BFRO', 1); d.drop(columns=['state']).round(3).to_csv(CACHE + '/habitat_features_bfro.csv', index=False)
run(b[b.cls == 'Class A'], 'BFRO clear sightings', 1) if (b.cls == 'Class A').any() else print('class labels', b.cls.unique())
run(nw.assign(lat=nw.lat.astype(float), lon=nw.lon.astype(float)), 'NAWAC', 1)
mn = feats(b[b.state == 'Minnesota'][['state', 'lon', 'lat']]); print('Minnesota reports', len(mn), mn[['elev', 'relief', 'water', 'road', 'city']].median().round(1).to_dict())
meta = [{'label': 'habitat_tests.py', 'value': open(__file__).read()},
        {'label': 'Layers', 'value': 'Natural Earth 1:10m rivers, lakes, roads and populated places (public domain); ETOPO 20-arc-minute elevation grid from the matplotlib basemap examples, about 23 miles between grid points, so elevation and relief are regional averages'}]
json.dump({'rows': rows, 'meta': meta}, open(sys.argv[1], 'w'), allow_nan=False)
''')
r = subprocess.run([sys.executable, sp, 'habitat_tests.json', os.path.join(wd_, '.cache')], capture_output=True, text=True); print(r.stdout[-5000:], r.stderr[-2500:])

