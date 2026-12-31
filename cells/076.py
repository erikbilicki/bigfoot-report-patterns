# Rerun the county model with shared reports removed and list counties high in both collections
# status: succeeded | started: 2026-12-31T05:23:30.622Z

import os,re,subprocess,sys
C=os.environ['CS_WORKDIR']+'/.cache/'
s=open(C+'county_model.py').read()
for m in re.finditer(r'to_csv\([^)]*\)|json\.dump\([^)]*\)|sys\.argv[^\n]*',s): print('WRITE>',m.group(0)[:160])
D=C+'dedup/'
s2=s.replace("/home/claude/results/nawac_history.json",D+"nawac_history.json")
s2=s2.replace("head(10).to_string())","head(12).to_string())")
open(D+'county_model_dedup.py','w').write(s2)
print('patched nawac path:',s2.count(D+'nawac_history.json'))
