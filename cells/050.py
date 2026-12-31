# Show how each script loads NAWAC rows and where it writes results
# status: succeeded | started: 2026-12-31T04:10:59.974Z

import os, json, pandas as pd
c = os.environ['CS_WORKDIR'] + '/.cache/'
h = json.load(open('/home/claude/results/nawac_history.json')); nw = pd.DataFrame(h['rows'])
print(nw.precision.value_counts().to_dict(), nw.state.value_counts().head(5).to_dict(), nw.kind.value_counts().to_dict(), nw.score.describe().round(1).to_dict())
print(nw.summary.value_counts().head(6).to_dict()); print(nw.score_notes.value_counts().head(4).to_dict())
print(nw[nw.precision != 'exact'].head(3)[['id', 'place', 'lat', 'lon', 'precision']].to_string())
print([(m['label'], str(m['value'])[:160]) for m in h['meta'] if len(str(m['value'])) < 2000])
for f in ['county_model.py', 'pattern_tests.py', 'habitat_tests.py', 'water_tests.py', 'followup_tests.py', 'landcover_model.py', 'county_forest.py']:
    t = open(c + f).read().split('\n'); print('\n==', f)
    for i, l in enumerate(t):
        if 'sys.argv' in l or 'to_csv' in l or 'json.dump' in l: print('   A', l.strip()[:220])
        if 'nawac_history' in l:
            for k in t[i:i + 3]: print('   N', k.strip()[:330])

