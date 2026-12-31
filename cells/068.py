# List test names and the persistence and exact-date code
# status: succeeded | started: 2026-12-31T05:12:29.816Z

import pandas as pd,re
C='/root/claude-science-work/claude-042486f3/.cache/'
a=pd.read_csv('/home/claude/results/all_tests_with_correction.csv')
for i,r in a.iloc[:68].iterrows(): print(i,'|',r.test[:45],'|',r['item'][:50],'|',r.value,r.n,'%.3g'%r.p)
s=open(C+'pattern_tests.py').read(); i=s.find('ersist'); print(s[i-1500:i+600])
s=open(C+'calendar_tests.py').read(); i=s.find('exact'); print(s[max(0,i-800):i+900])
