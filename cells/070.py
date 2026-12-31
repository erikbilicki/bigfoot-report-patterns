# Show saved review test rows and the figure helper names
# status: succeeded | started: 2026-12-31T05:14:32.707Z

import json,re
C='/root/claude-science-work/claude-042486f3/.cache/'
r=json.load(open('/home/claude/results/review_tests.json'))
rows=r['rows'] if isinstance(r,dict) and 'rows' in r else r
print(type(r), list(r.keys()) if isinstance(r,dict) else len(r))
for x in rows: print({k:(v if not isinstance(v,str) else v[:110]) for k,v in x.items() if k in('id','group','label','value','expected','n','p','reading')})
h=open(C+'figure_helpers_cell.py').read(); print(re.findall(r'^def \w+\(.*\):|^[A-Z_]+ = .*',h,flags=re.M)[:60])
