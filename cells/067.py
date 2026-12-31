# Read the bear test, exact-date logic and current test list
# status: succeeded | started: 2026-12-31T05:12:24.483Z

import pandas as pd
C='/root/claude-science-work/claude-042486f3/.cache/'
s=open(C+'followup_tests.py').read(); i=s.find('bear'); i=s.find('# ----------',2000); print(s[i:i+3300])
s=open(C+'calendar_tests.py').read(); print(s[:2600])
s=open(C+'pattern_tests.py').read(); i=s.find('cell'); print(s[i-300:i+1700])
pd.set_option('display.width',250); pd.set_option('display.max_colwidth',60)
a=pd.read_csv('/home/claude/results/all_tests_with_correction.csv'); print(a[['family','test','item','value','n','p']].to_string())
