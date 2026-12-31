# Check the columns available for the three review tests
# status: succeeded | started: 2026-12-31T04:59:21.209Z

import os, pandas as pd, re
C = os.environ['CS_WORKDIR'] + '/.cache/'
r = pd.read_csv('/home/claude/bfro_data/bfro_reports_geocoded.csv', low_memory=False); print(r.shape, list(r.columns)); print(r[['number', 'date', 'county', 'state', 'classification', 'title']].head(3).to_string())
print('date present', r.date.notna().sum(), '| coords', r.latitude.notna().sum(), '| observed text present', r.observed.notna().sum(), '| median text length', r.observed.str.len().median())
s = pd.read_csv('/home/claude/build/bfro_sightings.csv'); print(s.shape, list(s.columns)); print(s.head(2).to_string())
lc = pd.read_csv(C + 'nhgis-landcover/nhgis_county2020_tl2020_nlcd.csv', nrows=3); print([c for c in lc.columns if c.startswith('PROP_41') or c.startswith('PROP_90')], len(lc.columns))
src = open(C + 'followup_tests.py').read(); i = src.find('def agree'); print(src[i - 1800:i + 1500])

