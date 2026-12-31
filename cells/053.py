# List every result that changed after the NAWAC rerun
# status: succeeded | started: 2026-12-31T04:12:50.869Z

import os, json, numpy as np, pandas as pd
C = os.environ['CS_WORKDIR'] + '/.cache/'; R = '/home/claude/results/'; bk = C + 'before_full_nawac/'
log = json.load(open(C + 'rerun_full_nawac_log.json')); print('scripts finished:', list(log))
print(log['followup_tests.py'][:1500]); print(log['landcover_model.py'][-1700:])
tot = 0
for f in ['county_model', 'pattern_tests', 'habitat_tests', 'water_tests', 'followup_tests', 'landcover_model']:
    a = {r['id']: r for r in json.load(open(bk + f + '.json'))['rows']}; b = {r['id']: r for r in json.load(open(R + f + '.json'))['rows']}
    ch = [(k, a[k], b[k]) for k in a if k in b and (a[k]['value'] != b[k]['value'] or a[k].get('n') != b[k].get('n') or a[k]['label'] != b[k]['label'])]
    print('\n== %s: rows before %d, after %d, changed %d, ids gone %d, ids new %d' % (f, len(a), len(b), len(ch), len(set(a) - set(b)), len(set(b) - set(a)))); tot += len(ch)
    for k, x, y in ch:
        px, py = x.get('p'), y.get('p'); flip = '' if px is None or py is None or (px < 0.05) == (py < 0.05) else '  <-- crosses 0.05'
        print('  %s | %s | %s: %s -> %s | n %s -> %s | p %s -> %s%s' % (k, x['group'][:38], (x['label'] if x['label'] == y['label'] else x['label'] + ' => ' + y['label'])[:60], x['value'], y['value'], x.get('n'), y.get('n'), None if px is None else '%.2g' % px, None if py is None else '%.2g' % py, flip))
print('\nchanged rows in all:', tot)
t0 = pd.read_csv(bk + 'county_model_table.csv', dtype={'fips': str}).set_index('fips'); t1 = pd.read_csv(C + 'county_model_table.csv', dtype={'fips': str}).set_index('fips')
print('NAWAC reports placed in a county: before %d, after %d | counties whose NAWAC count changed %d | BFRO counts unchanged: %s' % (t0.nawac.sum(), t1.nawac.sum(), (t0.nawac != t1.nawac).sum(), bool((t0.bfro == t1.bfro).all())))
x = t1.assign(was=t0.nawac).sort_values('nawac', ascending=False).head(10)[['state_abbr', 'county', 'bfro', 'was', 'nawac']]; print(x.to_string())

