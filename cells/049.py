# Check the stored NAWAC table's fields and how each script takes its paths
# status: failed | started: 2026-12-31T04:10:49.164Z

import os, json, pandas as pd, collections
c = os.environ['CS_WORKDIR'] + '/.cache/'
h = json.load(open('/home/claude/results/nawac_history.json')); nw = pd.DataFrame(h['rows'])
print(nw.shape, list(nw.columns)); print(nw.head(3).to_string()); print(nw.precision.value_counts().to_dict(), nw.state.value_counts().head(6).to_dict(), nw.year.min(), nw.year.max())
print([m['label'] for m in h['meta']])
for m in h['meta']:
    if 'script' not in m['label'].lower(): print(m['label'], '=>', str(m['value'])[:300])
for f in ['county_model.py', 'pattern_tests.py', 'habitat_tests.py', 'water_tests.py', 'followup_tests.py', 'landcover_model.py', 'county_forest.py']:
    t = open(c + f).read().split('\n')
    print('\n==', f); [print('   ', l.strip()[:200]) for l in t if 'sys.argv' in l or 'to_csv' in l or 'json.dump' in l or ('open(' in l and "'w'" in l)]
print(sorted(os.listdir('/home/claude/results')))

