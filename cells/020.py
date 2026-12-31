# List the counties furthest above expectation even though none clears the false-discovery bar
# status: succeeded | started: 2026-12-31T01:33:56.131Z

import os, subprocess, sys, json
wd_ = os.environ.get('CS_WORKDIR', '.'); sp = os.path.join(wd_, '.cache', 'county_model.py'); s = open(sp).read()
old = "for f, r in top.head(12).iterrows():"
if old in s:
    s = s.replace(old, "print('alpha', round(a2, 3), 'smallest p', c.pv.min(), 'smallest q', c.q.min()); far = c.sort_values('pv').head(12); print(far[['county', 'state_abbr', 'bfro', 'exp2', 'pv', 'q']].round(4).to_string())\nfor f, r in far.iterrows():")
    s = s.replace("add('County model: counties above expectation', '%s, %s' % (r.county, r.state_abbr), r.bfro, r.exp2, r.population_2020, r.q, 'Reports observed; expected from the model with state terms; n is 2020 population; p column is the false-discovery q')",
                  "add('County model: counties furthest above expectation', '%s, %s' % (r.county, r.state_abbr), r.bfro, r.exp2, r.population_2020, r.q, 'Reports observed; expected from the model with state terms; n is 2020 population; p column is the false-discovery q, and none is below 0.10')")
    s = s.replace("add('County model: counties above expectation', 'Counties flagged at q < 0.10'", "add('County model: counties furthest above expectation', 'Counties flagged at q < 0.10'")
    open(sp, 'w').write(s)
r = subprocess.run([sys.executable, sp, 'county_model.json', os.path.join(wd_, '.cache')], capture_output=True, text=True)
o = r.stdout; i = o.find('alpha'); print(o[i:i+1700], r.stderr[-1200:])
d = json.load(open('county_model.json'))['rows']; print(len(d), len({x['id'] for x in d}), sorted({x['group'] for x in d}))

