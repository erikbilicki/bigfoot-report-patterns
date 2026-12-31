# Give every habitat row a unique id
# status: succeeded | started: 2026-12-31T01:17:58.717Z

import os, subprocess, sys, json
wd_ = os.environ.get('CS_WORKDIR', '.'); sp = os.path.join(wd_, '.cache', 'habitat_tests.py'); s = open(sp).read()
old = "json.dump({'rows': rows, 'meta': meta}"
if "hab-%02d" not in s: s = s.replace(old, "for i, r_ in enumerate(rows, 1): r_['id'] = 'hab-%02d' % i\n" + old); open(sp, 'w').write(s)
r = subprocess.run([sys.executable, sp, 'habitat_tests.json', os.path.join(wd_, '.cache')], capture_output=True, text=True); print(r.stderr[-800:])
d = json.load(open('habitat_tests.json'))['rows']; print(len(d), len({x['id'] for x in d}), [(x['group'][9:30], x['label'][:12], x['value'], x['expected']) for x in d if 'road' in x['label']])

