# Rerun with the clear-sighting subset included
# status: succeeded | started: 2026-12-31T01:17:43.504Z

import os, subprocess, sys
wd_ = os.environ.get('CS_WORKDIR', '.'); sp = os.path.join(wd_, '.cache', 'habitat_tests.py'); s = open(sp).read()
old = "run(b[b.cls == 'Class A'], 'BFRO clear sightings', 1) if (b.cls == 'Class A').any() else print('class labels', b.cls.unique())"
if old in s: s = s.replace(old, "run(b[b.cls == 'A'], 'BFRO clear sightings', 1)"); open(sp, 'w').write(s)
r = subprocess.run([sys.executable, sp, 'habitat_tests.json', os.path.join(wd_, '.cache')], capture_output=True, text=True); print(r.stdout[-5000:], r.stderr[-1500:])

