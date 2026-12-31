# Redo the correction across all tests with the rerun NAWAC results
# status: failed | started: 2026-12-31T04:14:43.323Z

import os, json, glob, numpy as np, pandas as pd
C = os.environ['CS_WORKDIR'] + '/.cache/'; R = '/home/claude/results/'
a = pd.read_csv(R + 'all_tests_with_correction.csv'); print(a.shape, list(a.columns)); print(a.head(3).to_string())
new = {}
for f in glob.glob(R + '*.json'):
    try: j = json.load(open(f))
    except Exception: continue
    if isinstance(j, dict) and 'rows' in j:
        for r in j['rows']:
            if isinstance(r, dict) and 'id' in r and 'p' in r: new[(os.path.basename(f)[:-5], r['id'])] = r
idc = [c for c in a.columns if c.lower() in ('id', 'test_id')][0]; src = [c for c in a.columns if c.lower() in ('table', 'source', 'file', 'result_table')]
print('id column', idc, '| table column', src, '| ids unique', a[idc].is_unique)
byid = {}
for (f, i), r in new.items(): byid.setdefault(i, []).append((f, r))
print('ids found in one current table: %d of %d | in several: %d | missing: %s' % (sum(len(byid.get(i, [])) == 1 for i in a[idc]), len(a), sum(len(byid.get(i, [])) > 1 for i in a[idc]), [i for i in a[idc] if i not in byid]))

