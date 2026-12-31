# First look at moon phase, weekday and date heaping in the BFRO file
# status: succeeded | started: 2026-12-31T00:02:18.657Z

import pandas as pd, numpy as np, scipy.stats as st
raw = pd.read_csv('/home/claude/bfro_data/bfro_reports_geocoded.csv')
d = raw.dropna(subset=['date']).copy(); d['date']=pd.to_datetime(d.date); d=d[d.date.dt.year>=1970]
print(len(d), 'dated reports since 1970; with moon phase:', int(d.moon_phase.notna().sum()), '; with temperature:', int(d.temperature_high.notna().sum()))
dom = d.date.dt.day.value_counts().sort_index()
print('day-of-month counts: 1st', int(dom.get(1,0)), '15th', int(dom.get(15,0)), 'median other day', int(dom.drop([1,15]).median()))
e = d[~d.date.dt.day.isin([1,15])].copy()    # drop days that look like placeholders for an unknown day
print('kept after dropping 1st and 15th:', len(e))
def moon(df, label):
    m = df.moon_phase.dropna()
    bins = np.floor(((m + 1/16) % 1) * 8).astype(int)   # 8 phases centred on new, quarter, full
    obs = np.bincount(bins, minlength=8)
    chi, p = st.chisquare(obs)
    names = ['new','waxing crescent','first quarter','waxing gibbous','full','waning gibbous','last quarter','waning crescent']
    print(label, 'n=%d' % len(m), dict(zip(names, obs.tolist())), 'chi2=%.1f p=%.3f' % (chi, p), '| full-moon bin share %.1f%% (12.5%% if even)' % (100*obs[4]/obs.sum()))
moon(e, 'all')
moon(e[e.classification=='Class A'], 'Class A')
moon(e[e.classification=='Class B'], 'Class B')
wd = e.date.dt.dayofweek.value_counts().sort_index(); chi,p = st.chisquare(wd.values)
print('weekday Mon..Sun', wd.tolist(), 'chi2=%.1f p=%.2g' % (chi,p), '| Sat+Sun share %.1f%% (28.6%% if even)' % (100*wd.loc[[5,6]].sum()/wd.sum()))
print('month', e.date.dt.month.value_counts().sort_index().tolist())
print(e[['temperature_high','precip_intensity','cloud_cover','visibility']].describe().loc[['count','mean','50%']].round(2).to_string())
print('share with any precipitation recorded: %.1f%%' % (100*(e.precip_intensity.fillna(0)>0).mean()), '| precip_type', e.precip_type.value_counts(dropna=False).to_dict())

