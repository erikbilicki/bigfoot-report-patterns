# Read 2015 page 2, merge all five years of forest data, and rerun the county model
# status: succeeded | started: 2026-12-31T02:22:33.681Z

import json, os, subprocess, sys, pandas as pd
F = '/home/claude/county_data/forest/'
def up(p):
    raw = open(p).read(); j = json.loads(raw[raw.index('{'):raw.rindex('}') + 1]); return pd.DataFrame([f['attributes'] for f in j['features']]), j.get('exceededTransferLimit')
d, more = up('/mnt/user-data/uploads/5d714278-attachment.txt'); print('2015 page 2 rows', len(d), 'more pages flagged:', more)
p1 = pd.read_csv(F + 'layer2_2015.csv', dtype={'state_cnty_fips': str}); print('overlap with 2015 page 1:', d.state_cnty_fips.isin(p1.state_cnty_fips).sum()); d.to_csv(F + 'layer2_2015_p2.csv', index=False)
d17, _ = up('/mnt/user-data/uploads/6592bccb-attachment.txt'); d17.to_csv(F + 'layer0_2017.csv', index=False)
rd = lambda f: pd.read_csv(F + f, dtype={'state_cnty_fips': str})
years = [(2019, [rd('fia2019_all.csv')]), (2018, [rd('layer3_2018.csv'), rd('layer3_2018_p2.csv')]), (2017, [rd('layer0_2017.csv')]), (2016, [rd('layer1_2016.csv'), rd('layer1_2016_p2.csv')]), (2015, [rd('layer2_2015.csv'), rd('layer2_2015_p2.csv')])]
m = pd.DataFrame(columns=['state_cnty_fips', 'sampledlandwater_acres', 'foresland_acres', 'year'])
for y, parts in years:
    e = pd.concat(parts, ignore_index=True)[['state_cnty_fips', 'sampledlandwater_acres', 'foresland_acres']]; e = e[(e.foresland_acres > 0) & (e.sampledlandwater_acres > 0)].drop_duplicates('state_cnty_fips')
    print(y, 'counties with a value', len(e)); m = pd.concat([m, e[~e.state_cnty_fips.isin(m.state_cnty_fips)].assign(year=y)], ignore_index=True)
m.to_csv(F + 'forest_merged.csv', index=False); print('merged', len(m), 'by year used', m.year.value_counts().sort_index().to_dict())
c = pd.read_csv('/home/claude/county_data/usc/data/us-counties.csv', dtype={'fips': str}); c = c[~c.state_abbr.isin(['AK', 'HI', 'PR'])]; c['ok'] = c.fips.isin(m.state_cnty_fips)
g = c.groupby('state_abbr').ok.agg(['size', 'sum']); print('48-state counties covered', int(c.ok.sum()), 'of', len(c), '| blank:', g[g['sum'] == 0].index.tolist(), '| partly:', {k: '%d of %d' % (v['sum'], v['size']) for k, v in g[(g['sum'] > 0) & (g['sum'] < 0.9 * g['size'])].to_dict('index').items()})
wd_ = os.environ.get('CS_WORKDIR', '.'); sp = os.path.join(wd_, '.cache', 'county_forest.py'); s = open(sp).read()
s = s.replace("2019 where available and 2017 otherwise, supplied", "the latest of 2019, 2018, 2017, 2016 and 2015 that has a value for the county, supplied"); open(sp, 'w').write(s)
r = subprocess.run([sys.executable, sp, 'county_model.json', os.path.join(wd_, '.cache')], capture_output=True, text=True); print(r.stdout[-6500:], r.stderr[-2500:])

