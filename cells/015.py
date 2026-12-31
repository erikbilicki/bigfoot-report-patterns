# Use proper county names in the shared-county rows and rewrite the table
# status: succeeded | started: 2026-12-31T00:48:40.485Z

import os, subprocess, sys, json
sp = os.path.join(os.environ.get('CS_WORKDIR', '.'), '.cache', 'pattern_tests.py'); s = open(sp).read()
a = "allc = [(s, norm(f['properties']['name'])) for f in gj['features'] for s in S4 if f['id'][:2] == FI[s]]"
assert a in s and "c.title()" in s
s = s.replace(a, a + "\nNAMES = {(s, norm(f['properties']['name'])): f['properties']['name'] for f in gj['features'] for s in S4 if f['id'][:2] == FI[s]}").replace("c.title()", "NAMES[(s, c)]")
open(sp, 'w').write(s)
r = subprocess.run([sys.executable, sp, 'pattern_tests.json'], capture_output=True, text=True); print(r.stderr[-800:])
d = json.load(open('pattern_tests.json'))['rows']; print(len(d), [x['label'] for x in d[-6:]], d[15]['value'], d[15]['expected'], d[15]['p'])

