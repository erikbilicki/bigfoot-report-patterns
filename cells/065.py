# List scripts and data available for the second-pass analyses
# status: succeeded | started: 2026-12-31T05:11:57.918Z

import os, glob, json, pandas as pd
C='/root/claude-science-work/claude-042486f3/.cache/'
for f in sorted(os.listdir(C)): print(f, os.path.getsize(C+f) if os.path.isfile(C+f) else 'dir')
print(sorted(os.listdir('/home/claude/results'))[:80])
for s in ['landcover_model.py','pattern_tests.py','followup_tests.py']:
    if os.path.exists(C+s):
        src=open(C+s).read(); print('=====',s,len(src)); print(src[:2500])
