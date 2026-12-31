# Read the 2017 forest page, fill the blank counties, and rerun the county model with forest
# status: succeeded | started: 2026-12-31T02:18:33.524Z

import json, os, subprocess, sys, pandas as pd
raw = open('/mnt/user-data/uploads/6592bccb-attachment.txt').read(); j = json.loads(raw[raw.index('{'):raw.rindex('}') + 1])
d17 = pd.DataFrame([f['attributes'] for f in j['features']]); print('2017 rows', len(d17), 'unique', d17.state_cnty_fips.nunique(), 'more pages flagged:', j.get('exceededTransferLimit'))
d19 = pd.read_csv('/home/claude/county_data/forest/fia2019_all.csv', dtype={'state_cnty_fips': str}); d19 = d19[(d19.foresland_acres > 0) & (d19.sampledlandwater_acres > 0)]
d17 = d17[(d17.foresland_acres > 0) & (d17.sampledlandwater_acres > 0)]
m = pd.concat([d19.assign(year=2019), d17[~d17.state_cnty_fips.isin(d19.state_cnty_fips)].assign(year=2017)], ignore_index=True)
m.to_csv('/home/claude/county_data/forest/forest_merged.csv', index=False); print('merged', len(m), m.year.value_counts().to_dict())
both = d19.merge(d17, on='state_cnty_fips', suffixes=('19', '17')); a = both.foresland_acres19 / both.sampledlandwater_acres19; b = both.foresland_acres17 / both.sampledlandwater_acres17
print('counties in both years', len(both), 'correlation of forest share %.4f' % a.corr(b), 'median absolute difference %.1f points' % (100 * (a - b).abs().median()))
c = pd.read_csv('/home/claude/county_data/usc/data/us-counties.csv', dtype={'fips': str}); c = c[~c.state_abbr.isin(['AK', 'HI', 'PR'])]; c['ok'] = c.fips.isin(m.state_cnty_fips)
g = c.groupby('state_abbr').ok.agg(['size', 'sum']); print('48-state counties covered', int(c.ok.sum()), 'of', len(c)); print('still blank:', g[g['sum'] == 0].index.tolist()); print('partly:', {k: '%d of %d' % (v['sum'], v['size']) for k, v in g[(g['sum'] > 0) & (g['sum'] < 0.95 * g['size'])].to_dict('index').items()})
wd_ = os.environ.get('CS_WORKDIR', '.'); sp = os.path.join(wd_, '.cache', 'county_forest.py'); s = open(sp).read()
s = s.replace("/home/claude/county_data/forest/fia2019_all.csv", "/home/claude/county_data/forest/forest_merged.csv")
s = s.replace("sub = d.state_abbr.isin(['TX', 'AR'])", "sub = d.state_abbr.isin(['TX', 'AR', 'OK', 'LA'])").replace("'Raw county counts, Arkansas and forested Texas'", "'Raw county counts, counties with forest data'").replace("Rank correlation across the Arkansas and Texas counties that have forest data", "Rank correlation across the Texas, Oklahoma, Arkansas and Louisiana counties that have forest data")
s = s.replace("East Texas and Arkansas counties with forest data:", "Four-state counties with forest data:")
s = s.replace("Forest Service FIA Landcover County Estimates 2019 (forest land acres over sampled land and water acres), supplied by the user from the agency API on 2026-12-30;", "Forest Service FIA Landcover County Estimates (forest land acres over sampled land and water acres), 2019 where available and 2017 otherwise, supplied by the user from the agency API on 2026-12-30;")
open(sp, 'w').write(s)
r = subprocess.run([sys.executable, sp, 'county_model.json', os.path.join(wd_, '.cache')], capture_output=True, text=True); print(r.stdout[-6000:], r.stderr[-2500:])

