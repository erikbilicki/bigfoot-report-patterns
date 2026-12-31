# Print the full test inventory as a compact table for the paper's appendix
# status: succeeded | started: 2026-12-31T03:41:54.201Z

import pandas as pd, re
A = pd.read_csv('all_tests_with_correction.csv')
def fp(p): return '< 0.001' if p < 0.001 else ('%.3f' % p)
def short(t):
    t = re.sub(r'^(County model: |Land cover: |With forest cover: |Habitat: |Water type: )', '', t); return t
def fv(v): return ('%.0f' % v) if abs(v) >= 100 else ('%.2f' % v)
for fam, g in A.groupby('family', sort=False):
    print('##', fam)
    for _, r in g.iterrows(): print('| %s | %s | %s | %s | %s | %s |' % (short(r.test), r['item'], fv(r.value), fp(r.p), fp(r.q_all), 'yes' if r.survives else ('no' if r.nominal else 'null')))

