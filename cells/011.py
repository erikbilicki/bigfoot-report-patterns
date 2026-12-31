# Check each NAWAC row's coordinates against its named county, repair or fall back to the county centre, and write the NAWAC table
# status: succeeded | started: 2026-12-31T00:30:50.552Z

import json, re, os, numpy as np, pandas as pd, collections
from matplotlib.path import Path
FIPS = {'AL':'01','AK':'02','AZ':'04','AR':'05','CA':'06','CO':'08','CT':'09','FL':'12','GA':'13','ID':'16','IL':'17','IN':'18','IA':'19','KS':'20','KY':'21','LA':'22','ME':'23','MD':'24','MA':'25','MI':'26','MN':'27','MS':'28','MO':'29','MT':'30','NE':'31','NV':'32','NH':'33','NJ':'34','NM':'35','NY':'36','NC':'37','ND':'38','OH':'39','OK':'40','OR':'41','PA':'42','SC':'45','SD':'46','TN':'47','TX':'48','UT':'49','VT':'50','VA':'51','WA':'53','WV':'54','WI':'55','WY':'56'}
NAME = {'AR':'Arkansas','CA':'California','FL':'Florida','LA':'Louisiana','MA':'Massachusetts','MN':'Minnesota','MO':'Missouri','MS':'Mississippi','NY':'New York','OH':'Ohio','OK':'Oklahoma','OR':'Oregon','PA':'Pennsylvania','SD':'South Dakota','TX':'Texas','VA':'Virginia','WA':'Washington','WI':'Wisconsin','WY':'Wyoming','MI':'Michigan','IN':'Indiana','TN':'Tennessee','NE':'Nebraska'}
norm = lambda s: re.sub(r'[^a-z]', '', s.lower().replace('parish','').replace('county',''))
gj = json.load(open('/home/claude/nawac/counties.geojson'))
cty = {}
for f in gj['features']:
    polys = [f['geometry']['coordinates']] if f['geometry']['type']=='Polygon' else f['geometry']['coordinates']
    rings = [np.asarray(p[0]) for p in polys]
    allp = np.vstack(rings)
    cty[(f['id'][:2], norm(f['properties']['name']))] = (rings, allp.min(0), allp.max(0), f['properties']['name'])
def inside(key, lat, lon, pad=0.12):
    rings, lo, hi, _ = cty[key]
    if not (lo[0]-pad <= lon <= hi[0]+pad and lo[1]-pad <= lat <= hi[1]+pad): return False
    if any(Path(r).contains_point((lon, lat)) for r in rings): return True
    return any(np.min(np.hypot(r[:,0]-lon, r[:,1]-lat)) < pad for r in rings)     # within about 8 miles of the county line
chunks, cur = [], None
for line in open('/home/claude/nawac/rows.txt'):
    line = line.strip()
    if line.startswith('#'): cur = []; chunks.append(cur); continue
    p = line.split(',')
    cur.append(dict(case=p[0], year=int(p[1]), cls=p[2], st=p[3], county=p[4], lat=float(p[5]), lon=float(p[6]), w=int(p[7]), k=p[8], x=int(p[9])))
existing = {f[6:-5] for f in os.listdir('/home/claude/build/docs/reports2') if f.startswith('nawac-')}
rows, how, skipped = [], collections.Counter(), collections.Counter()
seen = set()
for ch in chunks:
    for i, r in enumerate(ch):
        if r['case'] in seen or r['case'] in existing: skipped['duplicate or already loaded'] += 1; continue
        seen.add(r['case'])
        key = (FIPS.get(r['st'], '??'), norm(r['county']))
        if key not in cty: skipped['no county match'] += 1; continue
        cands = [('as listed', r['lat'], r['lon'])]
        if i > 0: cands.append(('repaired', ch[i-1]['lat'], ch[i-1]['lon']))
        if i + 1 < len(ch): cands.append(('repaired', ch[i+1]['lat'], ch[i+1]['lon']))
        pick = next((c for c in cands if inside(key, c[1], c[2])), None)
        if pick is None:
            _, lo, hi, _ = cty[key]; pick = ('county centre', float((lo[1]+hi[1])/2), float((lo[0]+hi[0])/2))
        how[pick[0]] += 1
        w = 15 if r['w'] >= 2 else 8
        t = 10 if (r['x'] == 1 or r['k'] in ('S','T')) else 0
        score = w + t + 12 + 8
        kind = {'V':'sighting','S':'sounds','T':'tracks','O':'other'}[r['k']]
        who = ('%d witnesses' % r['w']) if r['w'] >= 2 else ('one witness' if r['w'] == 1 else 'witness count not stated')
        what = {'V':'Visual sighting','S':'Sounds only','T':'Tracks or other trace, no sighting','O':'Other encounter'}[r['k']]
        rows.append({'id': 'nawac-' + r['case'], 'event_date': str(r['year']) if r['year'] else '', 'posted': str(r['year']) if r['year'] else '',
                     'state': NAME.get(r['st'], r['st']), 'place': '%s County, %s' % (cty[key][3], NAME.get(r['st'], r['st'])) if r['st'] != 'LA' else '%s Parish, Louisiana' % cty[key][3],
                     'lat': round(pick[1], 4), 'lon': round(pick[2], 4), 'precision': 'county' if pick[0] == 'county centre' else 'exact',
                     'kind': kind, 'source_type': 'group', 'source_name': 'NAWAC case %s (class %s)' % (r['case'], r['cls']),
                     'url': 'https://reports.woodape.org/data', 'outlets': 1,
                     'summary': '%s, %s%s.' % (what, who, '; a physical trace is mentioned' if r['x'] == 1 and r['k'] == 'V' else ''),
                     'score': score, 'score_notes': 'witnesses %d, trace %d, source 12, detail 8, follow-up 0' % (w, t)})
meta = [{'label': 'How this was made', 'value': 'Rows read from the NAWAC public database page on 2026-12-30 through an automated page reader. Each position was checked against the named county: %d kept as listed, %d repaired from a neighbouring row where the reader had shifted the column, %d placed at the county centre. Skipped: %s.' % (how['as listed'], how['repaired'], how['county centre'], dict(skipped))},
        {'label': 'Coverage', 'value': '%d reports dated 2020 or earlier; the 26 reports from 2021 on are stored separately' % len(rows)}]
json.dump({'rows': rows, 'meta': meta}, open('nawac_history.json', 'w'), allow_nan=False)
df = pd.DataFrame(rows)
print(len(rows), dict(how), dict(skipped))
print(df.state.value_counts().to_dict())
print(df.groupby(df.event_date.str[:3] + '0s').size().to_dict())
print(df[df.state == 'Minnesota'][['id','event_date','place','lat','lon','precision','summary']].to_string(index=False))
print(df[df.state == 'Texas'].place.value_counts().head(8).to_dict())
print(os.path.abspath('nawac_history.json'))

