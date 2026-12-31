# Read 2018 page 2 and see which blank counties it fills
# status: succeeded | started: 2026-12-31T02:21:51.222Z

import json, pandas as pd
F = '/home/claude/county_data/forest/'
raw = open('/mnt/user-data/uploads/2cc52ca1-attachment.txt').read(); j = json.loads(raw[raw.index('{'):raw.rindex('}') + 1])
d = pd.DataFrame([f['attributes'] for f in j['features']]); print('rows', len(d), 'more pages flagged:', j.get('exceededTransferLimit'))
d = d[(d.foresland_acres > 0) & (d.sampledlandwater_acres > 0)]; p1 = pd.read_csv(F + 'layer3_2018.csv', dtype={'state_cnty_fips': str}); print('overlap with 2018 page 1:', d.state_cnty_fips.isin(p1.state_cnty_fips).sum())
d.to_csv(F + 'layer3_2018_p2.csv', index=False)
held = pd.read_csv(F + 'forest_merged.csv', dtype={'state_cnty_fips': str})
for f in ['layer3_2018.csv', 'layer1_2016.csv', 'layer2_2015.csv']:
    e = pd.read_csv(F + f, dtype={'state_cnty_fips': str}); held = pd.concat([held, e[~e.state_cnty_fips.isin(held.state_cnty_fips)]], ignore_index=True)
new = d[~d.state_cnty_fips.isin(held.state_cnty_fips)]; print('new counties', len(new), 'by state code:', new.state_cnty_fips.str[:2].value_counts().sort_index().to_dict())
c = pd.read_csv('/home/claude/county_data/usc/data/us-counties.csv', dtype={'fips': str}); c = c[~c.state_abbr.isin(['AK', 'HI', 'PR'])]
ok = c.fips.isin(held.state_cnty_fips) | c.fips.isin(d.state_cnty_fips); g = c.assign(ok=ok).groupby('state_abbr').ok.agg(['size', 'sum'])
print('48-state coverage would be', int(ok.sum()), 'of', len(c), '| still blank:', g[g['sum'] == 0].index.tolist(), '| Virginia', '%d of %d' % (g.loc['VA', 'sum'], g.loc['VA', 'size']), '| Texas', '%d of %d' % (g.loc['TX', 'sum'], g.loc['TX', 'size']))

