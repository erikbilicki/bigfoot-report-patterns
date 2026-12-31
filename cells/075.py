# Read the county model script's inputs and residual definition
# status: succeeded | started: 2026-12-31T05:23:24.258Z

import os
C=os.environ['CS_WORKDIR']+'/.cache/'
s=open(C+'county_model.py').read(); print(s[:1500]); i=s.find('rb ='); i=s.find('rb'); print('....'); print(s[s.find('sub =')-1200:s.find('sub =')+900])
