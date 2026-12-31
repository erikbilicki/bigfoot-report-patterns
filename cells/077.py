# Run the patched county model on the list without shared reports
# status: succeeded | started: 2026-12-31T05:23:35.250Z

import os,subprocess,sys
C=os.environ['CS_WORKDIR']+'/.cache/'; D=C+'dedup/'; os.makedirs(D+'cm_out',exist_ok=True)
r=subprocess.run([sys.executable,D+'county_model_dedup.py',D+'cm_out/county_model.json',D+'cm_out'],capture_output=True,text=True)
o=r.stdout; i=o.find('four states'); print(o[i-200:i+2500]); print(r.stderr[-800:])
# the same list with all reports, from the main result
r2=subprocess.run([sys.executable,C+'county_model.py','/tmp/cm_all.json','/tmp'],capture_output=True,text=True); o2=r2.stdout.replace('head(10)','') ; j=o2.find('four states'); print('ALL REPORTS:'); print(o2[j:j+1800])
