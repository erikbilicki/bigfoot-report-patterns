# Look at the saved county table, NAWAC rows and the bear table before running the follow-up tests
# status: succeeded | started: 2026-12-31T03:06:09.381Z

import os, json, glob, pandas as pd
cache = os.path.join(os.environ.get('CS_WORKDIR', '/home/claude'), '.cache')
print(sorted(os.listdir(cache)))
p = os.path.join(cache, 'county_model_table.csv')
if os.path.exists(p):
    t = pd.read_csv(p, dtype={'fips': str}); print(t.shape); print(t.head(3).T)
nw = pd.DataFrame(json.load(open('/home/claude/results/nawac_history.json'))['rows']); print(nw.shape, list(nw.columns)); print(nw.head(2).T); print(nw.precision.value_counts().to_dict(), nw.state.value_counts().head(6).to_dict())
b = pd.read_csv('/home/claude/build/bfro_sightings.csv'); print(list(b.columns), len(b))
try:
    x = pd.read_excel('/home/claude/base_data/foxon/Data.xlsx', sheet_name=None)
    for k, v in x.items(): print(k, v.shape, list(v.columns)[:12]); print(v.head(3))
except Exception as e: print('excel', repr(e))

