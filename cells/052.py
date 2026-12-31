# Write the full NAWAC table and rerun every script that uses NAWAC reports
# status: succeeded | started: 2026-12-31T04:12:08.985Z

import os, re, json, sys, subprocess, time, numpy as np, pandas as pd
C = os.environ['CS_WORKDIR'] + '/.cache/'; R = '/home/claude/results/'; bk = C + 'before_full_nawac/'
L = pd.read_csv(C + 'nawac_live_cases.csv', dtype={'case': str, 'fips': str}).fillna({'county': '', 'fname': ''})
oldj = json.load(open(bk + 'nawac_history.json')); old = {r['id'][-8:]: r for r in oldj['rows']}
c = pd.read_csv('/home/claude/county_data/usc/data/us-counties.csv', dtype={'fips': str}); c['fips'] = c.fips.str.zfill(5)
norm = lambda s: re.sub(r'[^a-z]', '', re.sub(r'\b(parish|county)\b', '', str(s).lower()))
key = {(s, norm(n)): (f, la, lo) for s, n, f, la, lo in zip(c.state_abbr, c.county, c.fips, c.latitude, c.longitude)}
SN = dict(zip(c.state_abbr, c.state)) if 'state' in c else {}
print('state name column present:', bool(SN), list(c.columns)[:12])
rows = []; n = dict(exact=0, blank=0, moved=0, unplaced=0, noyear=0, late=0)
for r in L.itertuples():
    if not np.isfinite(r.year): n['noyear'] += 1; continue
    if r.year > 2020: n['late'] += 1; continue
    lat, lon, prec = r.lat, r.lon, 'exact'
    if r.county == '': n['blank'] += 1                      # no county named: the listed position stands
    elif r.match: n['exact'] += 1
    else:                                                    # listed position is outside the county the list names: use that county's center
        k = key.get((r.st, norm(r.county)))
        if k is None: n['unplaced'] += 1
        else: lat, lon, prec = k[1], k[2], 'county'; n['moved'] += 1
    o = old.get(r.case, {})
    rows.append(dict(id='nawac-' + r.case, event_date=str(int(r.year)), posted=str(int(r.year)), state=SN.get(r.st, o.get('state', r.st)), place=o.get('place', (r.county + ', ' if r.county else '') + SN.get(r.st, r.st)),
                     lat=round(float(lat), 4), lon=round(float(lon), 4), precision=prec, kind=o.get('kind'), source_type='group', source_name='NAWAC case %s (class %s)' % (r.case, r.cls),
                     url='https://reports.woodape.org/data', outlets=1, summary=o.get('summary'), score=o.get('score'), score_notes=o.get('score_notes')))
print(n, '| rows written', len(rows), '| new to the table', sum(r['id'][-8:] not in old for r in rows))
meta = [{'label': 'How this was made', 'value': 'Read directly from the NAWAC public database page on 2026-12-30 (510 cases). Each listed position was checked against the county the list names: %d agree, %d have no county named and keep the listed position, %d fall outside the named county and were placed at that county center, %d could not be placed. The earlier copy, read through a page reader, held 455 of these and is kept as before_full_nawac.' % (n['exact'], n['blank'], n['moved'], n['unplaced'])},
        {'label': 'Coverage', 'value': '%d reports dated 2020 or earlier; %d reports from 2021 on and %d without a year are left out' % (len(rows), n['late'], n['noyear'])}]
json.dump({'rows': rows, 'meta': meta}, open(R + 'nawac_history.json', 'w'), allow_nan=False)
print(pd.DataFrame(rows).state.value_counts().head(6).to_dict())
jobs = [('county_model.py', [R + 'county_model.json', C]), ('county_forest.py', [R + 'county_model.json', C]), ('pattern_tests.py', [R + 'pattern_tests.json']),
        ('habitat_tests.py', [R + 'habitat_tests.json', C]), ('water_tests.py', [R + 'water_tests.json']), ('followup_tests.py', [C, R + 'followup_tests.json']), ('landcover_model.py', [C, R + 'landcover_model.json'])]
print('county_forest reads:', [l.strip()[:150] for l in open(C + 'county_forest.py').read().split('\n') if 'old =' in l or 'old=' in l][:2])
log = {}
for s, a in jobs:
    t0 = time.time(); p = subprocess.run([sys.executable, C + s] + a, capture_output=True, text=True); log[s] = p.stdout
    print('\n#### %s exit %d, %.0f s' % (s, p.returncode, time.time() - t0)); print(p.stdout[-1500:] if p.returncode == 0 else p.stdout[-600:] + '\nERR ' + p.stderr[-1500:])
    if p.returncode: break
json.dump(log, open(C + 'rerun_full_nawac_log.json', 'w'))

