# Read the 2018 forest page and see which blank counties it fills
# status: succeeded | started: 2026-12-31T02:20:51.570Z

import json, pandas as pd
raw = open('/mnt/user-data/uploads/7e423b22-attachment.txt').read(); j = json.loads(raw[raw.index('{'):raw.rindex('}') + 1])
d = pd.DataFrame([f['attributes'] for f in j['features']]); print('rows', len(d), 'unique', d.state_cnty_fips.nunique(), 'more pages flagged:', j.get('exceededTransferLimit'))
d = d[(d.foresland_acres > 0) & (d.sampledlandwater_acres > 0)]; d.to_csv('/home/claude/county_data/forest/layer3_2018.csv', index=False)
m = pd.read_csv('/home/claude/county_data/forest/forest_merged.csv', dtype={'state_cnty_fips': str})
both = m.merge(d, on='state_cnty_fips', suffixes=('', '_n')); a = both.foresland_acres / both.sampledlandwater_acres; b = both.foresland_acres_n / both.sampledlandwater_acres_n
print('overlap with what we have', len(both), 'forest share correlation %.4f' % a.corr(b), '| by year already held:', both.year.value_counts().to_dict())
new = d[~d.state_cnty_fips.isin(m.state_cnty_fips)]; print('new counties', len(new), 'by state code:', new.state_cnty_fips.str[:2].value_counts().sort_index().to_dict())
c = pd.read_csv('/home/claude/county_data/usc/data/us-counties.csv', dtype={'fips': str}); c = c[~c.state_abbr.isin(['AK', 'HI', 'PR'])]
ok = c.fips.isin(m.state_cnty_fips) | c.fips.isin(d.state_cnty_fips); g = c.assign(ok=ok).groupby('state_abbr').ok.agg(['size', 'sum'])
print('48-state coverage would be', int(ok.sum()), 'of', len(c), '| still blank:', g[g['sum'] == 0].index.tolist(), '| Texas', int(g.loc['TX', 'sum']), 'of', int(g.loc['TX', 'size']))

