# Look at the education file's layout and the saved land cover model script
# status: succeeded | started: 2026-12-31T04:10:14.020Z

import pandas as pd, os
p = '/mnt/user-data/uploads/73a48c02-Education2023.csv'
e = pd.read_csv(p, encoding='latin-1', dtype=str)
print(e.shape, list(e.columns)); print(e.head(4).to_string())
att = e['Attribute'].unique() if 'Attribute' in e.columns else []
print(len(att)); print(list(att))
c = os.environ['CS_WORKDIR'] + '/.cache/'
print(sorted(os.listdir(c)))
s = open(c + 'landcover_model.py').read(); print(len(s)); print(s[:6000])

