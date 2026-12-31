# Read the saved county placement code and the NAWAC handling in earlier scripts
# status: succeeded | started: 2026-12-31T04:10:37.302Z

import os, re
c = os.environ['CS_WORKDIR'] + '/.cache/'
s = open(c + 'county_model.py').read(); print(len(s)); print(s[:5200])
for f in ['followup_tests.py', 'water_tests.py', 'pattern_tests.py', 'habitat_tests.py', 'calendar_tests.py', 'find_clusters.py', 'tribal_lands.py', 'fit_baseline.py', 'county_forest.py']:
    t = open(c + f).read(); print('\n==', f, len(t), '| nawac lines:'); [print('   ', l[:230]) for l in t.split('\n') if 'nawac' in l.lower()][:1]
    for l in [l for l in t.split('\n') if 'nawac' in l.lower()][:6]: print('   ', l[:260])
print(sorted(os.listdir('/home/claude/nawac')))

