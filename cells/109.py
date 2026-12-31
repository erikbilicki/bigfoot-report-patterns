# Look at the inputs for the seven checks: columns, time-of-day text, persistence code
# status: succeeded | started: 2026-12-31T13:06:36.901Z

import os, re, json, pandas as pd, numpy as np
C = os.environ['CS_WORKDIR'] + '/.cache/'
s = pd.read_csv('/home/claude/build/bfro_sightings.csv'); print(s.shape, list(s.columns)); print(s.head(2).to_string()[:600])
r = pd.read_csv('/home/claude/bfro_data/bfro_reports_geocoded.csv', low_memory=False); print(r.shape, list(r.columns))
print(os.listdir('/home/claude/bfro_data'), os.listdir('/home/claude/bfro_new/soder')[:10])
for c in ['title', 'observed', 'location_details']:
    if c in r: print(c, '|', str(r[c].dropna().iloc[3])[:300])
h = pd.read_csv(C + 'habitat_features_bfro.csv'); print(h.shape, h.y.value_counts().to_dict())
src = open(C + 'pattern_tests.py').read(); i = src.find('decade'); print(src[max(0, i - 1500):i + 2500])
print([c for c in pd.read_csv(C + 'county_model_table.csv', nrows=2).columns])
