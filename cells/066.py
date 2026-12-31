# Inspect BFRO columns and the persistence and agreement code to reuse
# status: succeeded | started: 2026-12-31T05:12:03.618Z

import pandas as pd, json
C='/root/claude-science-work/claude-042486f3/.cache/'
b=pd.read_csv('/home/claude/build/bfro_sightings.csv'); print(b.shape); print(b.dtypes.to_string()); print(b.head(3).T.to_string()[:3000])
print(b['classification'].value_counts() if 'classification' in b else '')
src=open(C+'pattern_tests.py').read(); i=src.find('Persist'); print(src[max(0,i-1800):i+1500])
src=open(C+'landcover_model.py').read(); i=src.find('d = c[c.forest'); print(src[i:i+2500])
t=pd.read_csv(C+'county_model_table.csv',dtype={'fips':str}); print(t.columns.tolist()); print(t.head(3).to_string())
a=pd.read_csv('/home/claude/results/all_tests_with_correction.csv'); print(a.columns.tolist()); print(a.groupby(a.columns[0]).size().to_string())
