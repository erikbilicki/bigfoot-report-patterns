# Redo the correction across all tests with the rerun NAWAC results
# status: succeeded | started: 2026-12-31T04:15:00.628Z

import os, json, glob, numpy as np, pandas as pd
C = os.environ['CS_WORKDIR'] + '/.cache/'; R = '/home/claude/results/'; bk = C + 'before_full_nawac/'
a = pd.read_csv(bk + 'all_tests_with_correction.csv') if os.path.exists(bk + 'all_tests_with_correction.csv') else pd.read_csv(R + 'all_tests_with_correction.csv')
if not os.path.exists(bk + 'all_tests_with_correction.csv'): a.to_csv(bk + 'all_tests_with_correction.csv', index=False)
def table(folder):
    out = {}
    for f in ['county_model', 'pattern_tests', 'habitat_tests', 'water_tests', 'followup_tests', 'landcover_model', 'calendar_tests']:
        for r in json.load(open(folder + f + '.json'))['rows']: out.setdefault((r['group'], r['label']), []).append(r)
    return out
o, n = table(bk), table(R)
hit = [(t, i) in o for t, i in zip(a.test, a['item'])]; print('rows matched to a result table by test and item: %d of %d' % (sum(hit), len(a)))
print(a[~np.array(hit)][['family', 'test', 'item', 'value', 'p']].head(12).to_string())
upd = 0; a2 = a.copy()
for ix, (t, i) in enumerate(zip(a.test, a['item'])):
    if (t, i) in o and (t, i) in n and len(o[(t, i)]) == 1 and len(n[(t, i)]) == 1:
        ro, rn = o[(t, i)][0], n[(t, i)][0]
        if ro['p'] is not None and abs(ro['p'] - a.p[ix]) <= 1e-3 * max(abs(a.p[ix]), 1e-300) + 1e-12 or (ro['p'] is not None and np.isclose(ro['p'], a.p[ix], rtol=0.01)):
            if rn['p'] != ro['p'] or rn['value'] != ro['value']: upd += 1
            a2.loc[ix, 'p'] = rn['p']; a2.loc[ix, 'value'] = rn['value']; a2.loc[ix, 'n'] = rn['n']
print('rows whose value or p changed:', upd)
def bh(p):
    p = np.asarray(p, float); k = np.argsort(p); q = p[k] * len(p) / np.arange(1, len(p) + 1); q = np.minimum.accumulate(q[::-1])[::-1]; out = np.empty(len(p)); out[k] = np.minimum(q, 1); return out
print('check of the method on the old list: largest gap from the stored q %.4f' % np.abs(bh(a.p) - a.q_all).max())
a2['q_all'] = bh(a2.p).round(4); a2['nominal'] = a2.p < 0.05; a2['survives'] = a2.q_all < 0.05
print('tests %d | p below 0.05: %d (was %d) | hold after correction: %d (was %d) | largest p that holds %.4f' % (len(a2), a2.nominal.sum(), a.nominal.sum(), a2.survives.sum(), a.survives.sum(), a2.p[a2.survives].max()))
ch = a2[(a2.p != a.p) | (a2.survives != a.survives) | (a2.nominal != a.nominal)].assign(p_was=a.p, q_was=a.q_all, held_was=a.survives, value_was=a.value)
print(ch[['test', 'item', 'value_was', 'value', 'p_was', 'p', 'q_was', 'q_all', 'held_was', 'survives']].to_string())
print('\nleads (p below 0.05 that do not hold):'); print(a2[a2.nominal & ~a2.survives][['family', 'test', 'item', 'value', 'p', 'q_all']].to_string())
print(a2.groupby('family').agg(tests=('p', 'size'), nominal=('nominal', 'sum'), hold=('survives', 'sum')).to_string())
a2.to_csv('all_tests_with_correction.csv', index=False)

