# Agreement between the two databases after adding the duplicates found by the wider search and manual review
# status: succeeded | started: 2026-12-31T13:26:26.347Z

import json as _json, os as _os
MATCHED = _json.load(open(_os.environ['CS_WORKDIR'] + '/.cache/nawac_matched_cases.json'))   # NAWAC case numbers judged to match a BFRO report; kept out of the public archive, available on request
import os, json, numpy as np, pandas as pd, scipy.stats as st
from matplotlib.path import Path
C = os.environ['CS_WORKDIR'] + '/.cache/'; R = '/home/claude/results/'; rng = np.random.default_rng(20270104)
FOUR = {'48': 'Texas', '40': 'Oklahoma', '05': 'Arkansas', '22': 'Louisiana'}
gj = json.load(open('/home/claude/nawac/counties.geojson')); polys = []
for f in gj['features']:
    for p in ([f['geometry']['coordinates']] if f['geometry']['type'] == 'Polygon' else f['geometry']['coordinates']):
        a = np.asarray(p[0]); polys.append((f['id'], Path(a), a.min(0), a.max(0)))
lo_ = np.array([p[2] for p in polys]); hi_ = np.array([p[3] for p in polys])
def county_of(x, y):
    idx = np.where((lo_[:, 0] <= x) & (hi_[:, 0] >= x) & (lo_[:, 1] <= y) & (hi_[:, 1] >= y))[0]; return next((polys[i][0] for i in idx if polys[i][1].contains_point((x, y))), None)
ball = pd.read_csv('/home/claude/build/bfro_sightings.csv'); ball = ball[(ball.year >= 1970) & (ball.year <= 2021)]
b = ball[ball.state.isin(FOUR.values())].copy(); b['fips'] = [county_of(x, y) for x, y in zip(b.lon, b.lat)]; b = b[b.fips.notna()]
nw = pd.DataFrame(json.load(open(R + 'nawac_history.json'))['rows']); nw = nw[nw.state.isin(FOUR.values())].copy(); nw['case'] = nw.id.str.replace('nawac-', ''); nw['fips'] = [county_of(x, y) for x, y in zip(nw.lon, nw.lat)]; nw = nw.dropna(subset=['fips'])
IX = pd.read_csv(C + 'county_model_table.csv', dtype={'fips': str}); IX = IX[IX.fips.str[:2].isin(FOUR)].fips.values
dup = set(json.load(open(C + 'nawac_bfro_duplicates.json'))['likely_duplicates'])
clear = MATCHED['clear_first_review']; probable = MATCHED['probable_first_review']
print('reviewed cases present in the NAWAC table: clear %d of %d, probable %d of %d | already in the 74: %d' % (nw.case.isin(clear).sum(), len(clear), nw.case.isin(probable).sum(), len(probable), len(dup & set(clear + probable))))
best = pd.read_csv(C + 'dup_candidates_wide.csv', dtype={'case': str}); print('candidate cases reviewed by hand (score 3 or more): %d of %d with any BFRO report within 25 miles and 2 years' % ((best.score >= 3).sum(), len(best)))
yd = best[best.case.isin(clear + probable)]; print('year gap between the two databases for the %d added cases: %s' % (len(yd), (yd.byear - yd.nyear).value_counts().sort_index().to_dict()))
cnt = lambda fips: pd.Series(list(fips)).value_counts().reindex(IX).fillna(0).values
d7 = json.load(open(R + 'seventh_pass_tests.json')); rows = [r for r in d7['rows'] if not r['group'].startswith('Wider duplicate')]
def add(label, value, expected, n, p, reading): rows.append(dict(id='v8-%02d' % (len(rows) + 1), group='Wider duplicate search', label=label, value=round(float(value), 3), expected=expected, n=int(n), p=p, reading=reading))
for tag, dr in [('74 by wording', dup), ('74 plus 8 clear matches', dup | set(clear)), ('74 plus 8 clear and 4 probable matches', dup | set(clear) | set(probable))]:
    q = nw[~nw.case.isin(dr)]; x, y = cnt(b.fips), cnt(q.fips); m = (x > 0) | (y > 0); ra = st.spearmanr(x, y)[0]; rm = st.spearmanr(x[m], y[m])[0]
    k = rng.integers(0, m.sum(), (2000, m.sum())); ci = np.nanpercentile([st.spearmanr(x[m][i], y[m][i])[0] for i in k], [2.5, 97.5])
    print('%-40s removed %d (%.0f%% of 450) | all 470 counties %.3f | %d counties with a report in either %.3f (%.3f to %.3f)' % (tag, len(nw) - len(q), 100 * (len(nw) - len(q)) / len(nw), ra, m.sum(), rm, *ci))
    add('Shared reports removed: ' + tag + '; counties with a report in either collection', rm, round(float(ra), 3), m.sum(), None, 'Rank correlation of BFRO and NAWAC county counts; expected column is the value across all 470 counties; %d NAWAC reports removed; 95%% interval %.3f to %.3f from 2,000 resamples of counties' % (len(nw) - len(q), ci[0], ci[1]))
add('Candidate cases reviewed by hand', (best.score >= 3).sum(), None, len(best), None, 'NAWAC cases outside the first 74 with a BFRO report within 25 miles and two years; those with a match score of 3 or more were read against the BFRO title; 8 judged the same incident and 4 probably the same; the rest of the %d were not read' % len(best))
json.dump({'rows': rows}, open(R + 'seventh_pass_tests.json', 'w'), indent=1); print('saved', len(rows))
