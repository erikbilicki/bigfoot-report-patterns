# Look at the published bear, population and forest table and our BFRO file
# status: succeeded | started: 2026-12-30T23:43:33.852Z

import pandas as pd, numpy as np, importlib
for m in ['openpyxl','statsmodels','scipy']:
    try: importlib.import_module(m); print(m,'ok')
    except Exception as e: print(m,'MISSING',e)
xl = pd.ExcelFile('/home/claude/base_data/foxon/Data.xlsx')
print(xl.sheet_names)
fx = {s: xl.parse(s) for s in xl.sheet_names}
for s,d in fx.items():
    print(s, d.shape); print(d.head(60).to_string())
bf = pd.read_csv('/home/claude/build/bfro_sightings.csv')
print(bf.shape, bf.year.min(), bf.year.max())

