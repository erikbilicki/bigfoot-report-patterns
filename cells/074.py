# Find how counties high in both collections were chosen, and list dedup files
# status: succeeded | started: 2026-12-31T05:23:19.278Z

import os,re
C=os.environ['CS_WORKDIR']+'/.cache/'
print(os.listdir(C+'dedup'))
for fn in ['county_forest.py','county_model.py','landcover_model.py']:
    s=open(C+fn).read()
    for m in re.finditer(r'both',s): print(fn,'|',s[max(0,m.start()-700):m.start()+500].replace('\n','\n   ')); print('-----')
