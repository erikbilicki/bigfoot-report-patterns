# Read forest page 2, join both pages, and report coverage by state
# status: succeeded | started: 2026-12-31T02:12:01.192Z

import json, pandas as pd
def load(p):
    raw = open(p).read(); j = json.loads(raw[raw.index('{'):raw.rindex('}') + 1]); return pd.DataFrame([f['attributes'] for f in j['features']]), j.get('exceededTransferLimit')
d1 = pd.read_csv('/home/claude/county_data/forest/fia2019_page1.csv', dtype={'state_cnty_fips': str}); d2, more = load('/mnt/user-data/uploads/e34e6d94-attachment.txt')
print('page 2 rows', len(d2), 'more pages flagged:', more, '| overlap with page 1:', d2.state_cnty_fips.isin(d1.state_cnty_fips).sum())
d = pd.concat([d1, d2], ignore_index=True).drop_duplicates('state_cnty_fips'); d.to_csv('/home/claude/county_data/forest/fia2019_all.csv', index=False)
d['st'] = d.state_cnty_fips.str[:2]; d['ok'] = (d.foresland_acres > 0) & (d.sampledlandwater_acres > 0)
c = pd.read_csv('/home/claude/county_data/usc/data/us-counties.csv', dtype={'fips': str}); c = c[~c.state_abbr.isin(['AK', 'HI', 'PR'])]
m = c.merge(d, left_on='fips', right_on='state_cnty_fips', how='left'); m['ok'] = m.ok.fillna(False).astype(bool)
g = m.groupby('state_abbr').ok.agg(['size', 'sum']); g['pct'] = (100 * g['sum'] / g['size']).round(0)
print('counties total', len(d), '| 48-state counties with forest data:', int(m.ok.sum()), 'of', len(m))
print('states fully blank:', g[g['sum'] == 0].index.tolist()); print('states partly blank:', g[(g['sum'] > 0) & (g.pct < 95)].to_dict('index')); print('states 95%+ covered:', g[g.pct >= 95].index.tolist())

