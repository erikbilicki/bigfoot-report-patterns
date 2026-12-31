# Check NAWAC table columns and duplicate id format
# status: succeeded | started: 2026-12-31T08:29:00.640Z

import json, pandas as pd, os
C = os.environ['CS_WORKDIR'] + '/.cache/'
nw = pd.DataFrame(json.load(open('/home/claude/results/nawac_history.json'))['rows']); print(list(nw.columns)); print(nw.head(2).to_string())
dj = json.load(open(C + 'nawac_bfro_duplicates.json')); print(dj['likely_duplicates'][:5], str(dj['pairs'][:1])[:300])
