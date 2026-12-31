# Read forest page 1 and count which states have data and which are blank
# status: succeeded | started: 2026-12-31T02:11:50.858Z

import json, re, pandas as pd, os
raw = open('/mnt/user-data/uploads/5ede7bf4-attachment.txt').read()
j = json.loads(raw[raw.index('{'):raw.rindex('}') + 1])
d = pd.DataFrame([f['attributes'] for f in j['features']])
print(len(d), d.state_cnty_fips.nunique(), 'exceededTransferLimit', j.get('exceededTransferLimit'))
d['st'] = d.state_cnty_fips.str[:2]; d['ok'] = (d.foresland_acres > 0) & (d.sampledlandwater_acres > 0)
g = d.groupby('st').ok.agg(['size', 'sum']); print('states all present:', g[g['sum'] == g['size']].index.tolist()); print('states all blank:', g[g['sum'] == 0].index.tolist()); print('mixed:', g[(g['sum'] > 0) & (g['sum'] < g['size'])].to_dict('index'))
os.makedirs('/home/claude/county_data/forest', exist_ok=True); d.drop(columns=['st', 'ok']).to_csv('/home/claude/county_data/forest/fia2019_page1.csv', index=False)
m = d[d.st == '27'].assign(pct=lambda x: 100 * x.foresland_acres / x.sampledlandwater_acres).set_index('state_cnty_fips').pct.round(1); print(m.reindex(['27021', '27061', '27137', '27001', '27035', '27057', '27007']).to_dict())

