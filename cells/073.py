# Software versions, missing forest counties by state, exact values for rounding fixes
# status: succeeded | started: 2026-12-31T05:16:15.843Z

import sys, json, numpy, pandas, scipy, statsmodels, matplotlib, pandas as pd
print('python',sys.version.split()[0],'numpy',numpy.__version__,'pandas',pandas.__version__,'scipy',scipy.__version__,'statsmodels',statsmodels.__version__,'matplotlib',matplotlib.__version__)
c=pd.read_csv('/home/claude/county_data/usc/data/us-counties.csv',dtype={'fips':str}); c['fips']=c.fips.str.zfill(5); c=c[~c.state_abbr.isin(['AK','HI','PR'])]
f=pd.read_csv('/home/claude/county_data/forest/forest_merged.csv',dtype={'state_cnty_fips':str}); f=f[(f.foresland_acres>0)&(f.sampledlandwater_acres>0)]
print('counties',len(c),'forest file rows usable',len(f),'| in both',c.fips.isin(f.state_cnty_fips).sum())
m=c[~c.fips.isin(f.state_cnty_fips)]; print('missing',len(m)); print(m.state_abbr.value_counts().to_dict())
va=m[m.state_abbr=='VA']; print('VA missing names sample',va.iloc[:,1:4].head(3).to_string())
for fn in ['habitat_tests.json','county_model.json','landcover_model.json']:
    for r in json.load(open('/home/claude/results/'+fn))['rows']:
        if ('road' in r['label'] and 'clear' in r['group']) or ('relief' in r['label'].lower() and r['group'].startswith('County model: what')) or ('Evergreen' in r['label'] and 'by type' in r['group']): print(fn,r['group'][:40],'|',r['label'],r['value'],r['reading'][:120])
