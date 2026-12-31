# Fit the bear, population and forest baseline by state and score each state against it
# status: succeeded | started: 2026-12-30T23:44:01.457Z

import statsmodels.api as sm, json, os, scipy.stats as st, warnings
warnings.filterwarnings('ignore')
Y0, Y1 = 1997, 2015
src = fx['Sheet1'].copy()
us = src[src.Abbreviation.str.startswith('US-')].copy()
obs = bf[(bf.year>=Y0)&(bf.year<=Y1)].groupby('state').size().rename('observed')
us = us.merge(obs, left_on='State', right_index=True, how='left').fillna({'observed':0})
us['observed'] = us.observed.astype(int)
us['bears_k'] = us.Black_Bear_Population/1000
us['lpop'] = np.log(us.Human_Population); us['lforest'] = np.log(us.Forest_Area_Square_km)
us['note'] = ''
us.loc[us.Black_Bear_Population.isna(),'note'] = 'no bear estimate in source table'
us.loc[us.State=='Arizona','note'] = 'forest area in source table looks wrong (78.6 sq km)'
us.loc[us.State.isin(['Alaska','Hawaii']),'note'] = us.note.where(us.note!='', 'outside the lower 48; few or no reports in file')
fit_mask = (us.note=='') 
d = us[fit_mask].copy()
print('states in file not in table:', sorted(set(bf.state)-set(us.State)))
print('fit states:', len(d), 'window reports total:', int(us.observed.sum()), 'of', int(((bf.year>=Y0)&(bf.year<=Y1)).sum()))
X = sm.add_constant(d[['lpop','lforest','bears_k']])
nb = sm.NegativeBinomial(d.observed, X).fit(disp=0, maxiter=200)
print(nb.summary().tables[1])
alpha = nb.params['alpha']
b = nb.params['bears_k']; ci = nb.conf_int().loc['bears_k']
print('bear effect per 1,000 bears: %.1f%% (95%% CI %.1f%% to %.1f%%)' % ((np.exp(b)-1)*100,(np.exp(ci[0])-1)*100,(np.exp(ci[1])-1)*100))
# model without bears for comparison
nb0 = sm.NegativeBinomial(d.observed, X[['const','lpop','lforest']]).fit(disp=0, maxiter=200)
print('AIC with bears %.1f, without %.1f' % (nb.aic, nb0.aic))
# leave-one-out expected
rows=[]
for i in d.index:
    tr = d.drop(i); Xt = sm.add_constant(tr[['lpop','lforest','bears_k']])
    m = sm.NegativeBinomial(tr.observed, Xt).fit(disp=0, maxiter=200)
    xi = np.array([1, d.loc[i,'lpop'], d.loc[i,'lforest'], d.loc[i,'bears_k']])
    mu = float(np.exp(xi @ m.params[['const','lpop','lforest','bears_k']].values)); a = float(m.params['alpha'])
    n = 1/a; p = n/(n+mu); o = int(d.loc[i,'observed'])
    upper = float(st.nbinom.sf(o-1, n, p)); lower = float(st.nbinom.cdf(o, n, p))
    rows.append((i, mu, upper, lower))
loo = pd.DataFrame(rows, columns=['i','expected','p_high','p_low']).set_index('i')
d = d.join(loo); d['ratio'] = d.observed/d.expected
d['flag'] = np.where(d.p_high<0.05,'above baseline', np.where(d.p_low<0.05,'below baseline','within baseline'))
out = d[['State','observed','expected','ratio','p_high','p_low','flag','Black_Bear_Population','Human_Population','Forest_Area_Square_km']].sort_values('ratio',ascending=False)
pd.set_option('display.width',200)
print(out.round(2).to_string(index=False))
print(d.flag.value_counts().to_dict())
print(us[us.note!=''][['State','observed','note']].to_string(index=False))

