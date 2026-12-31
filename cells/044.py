# Rank Minnesota counties by the land cover pattern that goes with reports, for the search guide
# status: succeeded | started: 2026-12-31T03:55:09.127Z

assert 'd' in globals() and 'm' in globals(), 'kernel was reset'
import numpy as np, pandas as pd
lcv = ['decid', 'everg', 'mixed', 'woodwet', 'marsh', 'water']
d['cover_index'] = np.exp(sum(m.params[v] * X[v] for v in lcv + ['relief']))   # part of the model that is land cover and terrain only, people and land area left out
d['cover_pct'] = d.cover_index.rank(pct=True) * 100
mn = d[d.state_abbr == 'MN'].copy(); mn['unused'] = cnt.reindex(mn.index).fillna(0)
print('Minnesota counties:', len(mn), '| BFRO reports', int(mn.bfro.sum()), '| national percentile of cover index, MN median %.0f' % mn.cover_pct.median())
cols = ['county', 'bfro', 'exp', 'cover_pct', 'forest', 'woodwet', 'water', 'population_2020']
print(mn.sort_values('cover_index', ascending=False)[cols].head(15).round({'exp': 1, 'cover_pct': 0, 'forest': 0, 'woodwet': 0, 'water': 0}).to_string(index=False))
print('\ncounties with reports:'); print(mn[mn.bfro > 0].sort_values('bfro', ascending=False)[cols].head(12).round({'exp': 1, 'cover_pct': 0, 'forest': 0, 'woodwet': 0, 'water': 0}).to_string(index=False))
top = mn.sort_values('cover_index', ascending=False).head(15); print('\ntop 15 by cover index hold %d of %d Minnesota reports' % (top.bfro.sum(), mn.bfro.sum()))
b = pd.read_csv('/home/claude/build/bfro_sightings.csv'); q = b[(b.state == 'Minnesota') & (b.year >= 1970)]
print('Minnesota reports by season:', q.season.value_counts().to_dict(), '| by class:', q.cls.value_counts().to_dict(), '| by decade:', (q.year // 10 * 10).value_counts().sort_index().to_dict())
dt = pd.to_datetime(q.date, errors='coerce'); print('months (dated):', dt.dt.month.value_counts().sort_index().to_dict(), '| weekday Sat share %.0f%% of %d' % (100 * (dt.dt.dayofweek == 5).mean(), dt.notna().sum()))

