# Second-pass tests: class split, spatial check, episodes, filing proxy, null intervals, Foxon model, primary tests
# status: succeeded | started: 2026-12-31T05:13:43.940Z

import sys, json, warnings, numpy as np, pandas as pd, scipy.stats as st
warnings.filterwarnings('ignore')
C='/root/claude-science-work/claude-042486f3/.cache/'
sys.argv=['landcover_model.py', C, '/tmp/unused.json']; exec(open(C+'landcover_model.py').read().split('rows = []')[0])
import statsmodels.api as sm
from matplotlib.path import Path
from scipy.spatial import cKDTree
rng=np.random.default_rng(2027); OUT={}
B=pd.read_csv('/home/claude/build/bfro_sightings.csv'); B=B[(B.year>=1970)&(B.year<=2021)].copy()
print('BFRO reports 1970-2021:',len(B),'| class counts',B.cls.value_counts().to_dict())
# ---- counties for every report
gj=json.load(open('/home/claude/nawac/counties.geojson')); fips=np.full(len(B),None,dtype=object); P=np.c_[B.lon.values,B.lat.values]
for f in gj['features']:
    g=f['geometry']; rings=[g['coordinates']] if g['type']=='Polygon' else g['coordinates']
    for r in rings:
        a=np.asarray(r[0]); m=(P[:,0]>=a[:,0].min())&(P[:,0]<=a[:,0].max())&(P[:,1]>=a[:,1].min())&(P[:,1]<=a[:,1].max())
        if m.any():
            idx=np.where(m)[0]; hit=Path(a).contains_points(P[idx]); fips[idx[hit]]=f['id']
B['fips']=fips; print('placed in a county:',B.fips.notna().sum())
EX=['decid','everg','mixed','woodwet','marsh','water']
# ---- A. class split
print('\n== A. Land cover model by BFRO class')
res={}
for tag,sel in [('All',B.cls.notna()),('Class A',B.cls=='A'),('Class B',B.cls=='B')]:
    y=B[sel&B.fips.notna()].groupby('fips').size().reindex(d.index).fillna(0)
    m=fit(y,design(d,EX)); ci=m.conf_int(); res[tag]={}
    print('%s | reports %d'%(tag,y.sum()))
    for v in ['pop','land']+EX:
        res[tag][v]=[float(np.exp(m.params[v])),float(np.exp(ci.loc[v,0])),float(np.exp(ci.loc[v,1])),float(m.pvalues[v])]
        print('   %-34s %.2f (%.2f to %.2f) p %.2g'%(LAB[v],*res[tag][v]))
OUT['class_split']=res
# ---- B. spatial autocorrelation
print('\n== B. Spatial autocorrelation of county model residuals')
y=d.bfro; X=design(d,EX); m=fit(y,X); mu=m.predict(X); alpha=m.params['alpha']; pr=((y-mu)/np.sqrt(mu+alpha*mu**2)).values
tree=cKDTree(xyz(d.longitude.values,d.latitude.values)); nb=tree.query(xyz(d.longitude.values,d.latitude.values),k=7)[1][:,1:]
def moran(v):
    v=v-v.mean(); return (v*v[nb].mean(1)).sum()/(v*v).sum()
def mtest(v,n=999):
    o=moran(v); nul=np.array([moran(rng.permutation(v)) for _ in range(n)]); return o,(1+(nul>=o).sum())/(n+1)
X0=design(d,EX,fe=False); m0=fit(y,X0); mu0=m0.predict(X0); pr0=((y-mu0)/np.sqrt(mu0+m0.params['alpha']*mu0**2)).values
for lab,v in [('log(1+reports), raw',np.log1p(y.values)),('residuals, model without state terms',pr0),('residuals, model with state terms',pr)]:
    o,p=mtest(v); print("   Moran's I, 6 nearest counties, %-40s %.3f  p %.3g"%(lab,o,p)); OUT.setdefault('moran',{})[lab]=[float(o),float(p)]
g=pd.factorize(d.state_abbr)[0]
p0=sm.Poisson(y,X).fit(disp=0,maxiter=200)
mc=sm.NegativeBinomial(y,X).fit(start_params=np.r_[p0.params.values,0.5],method='bfgs',maxiter=2000,disp=0,cov_type='cluster',cov_kwds={'groups':g}); cic=mc.conf_int()
print('   Same model, standard errors clustered by state:'); OUT['clustered']={}
for v in ['pop','land']+EX:
    OUT['clustered'][v]=[float(np.exp(mc.params[v])),float(np.exp(cic.loc[v,0])),float(np.exp(cic.loc[v,1])),float(mc.pvalues[v]),float(m.pvalues[v])]
    print('   %-34s %.2f (%.2f to %.2f) p %.2g  [unclustered p %.2g]'%(LAB[v],*OUT['clustered'][v]))
# ---- C. persistence, reports and episodes
print('\n== C. Persistence')
B['dec']=(B.year//10*10).astype(int); B['cell']=np.floor(B.lat/0.25).astype(int).astype(str)+'_'+np.floor(B.lon/0.25).astype(int).astype(str)
def ptest(T,lab,n=1000):
    def stat(dec):
        t=pd.DataFrame({'cell':T.cell.values,'dec':dec}); cc=t.groupby('cell').agg(n=('dec','size'),k=('dec','nunique')); cc=cc[cc.n>=5]; return len(cc),(cc.k>=4).sum()
    o=stat(T.dec.values); nul=np.array([stat(T.groupby('state').dec.transform(lambda x: rng.permutation(x.values)).values)[1] for _ in range(n)])
    r=dict(units=int(len(T)),cells=int(o[0]),observed=int(o[1]),expected=float(nul.mean()),p_low=float((nul<=o[1]).mean()),p_high=float((nul>=o[1]).mean()))
    print('   %-52s units %d, cells %d, in 4+ decades %d, expected %.1f, share of shuffles <= observed %.3f, >= observed %.3f'%(lab,*list(r.values()))); OUT.setdefault('persistence',{})[lab]=r
ptest(B,'reports (as in the paper)')
E1=B.sort_values('year').drop_duplicates(['cell','year']); ptest(E1,'one per cell and year')
E=B.sort_values(['cell','year'])[['cell','year','state']].drop_duplicates(['cell','year']); E['new']=(E.groupby('cell').year.diff().fillna(99)>1); E2=E[E.new].copy(); E2['dec']=(E2.year//10*10).astype(int)
ptest(E2,'one per run of consecutive years in a cell')
# ---- D. filing-order proxy
print('\n== D. Event year against filing order (report number as proxy)')
S=B.sort_values('report').copy(); roll=S.year.rolling(200,min_periods=20).quantile(0.9).shift(1); S['filed']=roll.cummax().bfill().round(); S['lag']=(S.filed-S.year).clip(lower=0)
print('   rank correlation, report number with event year: %.3f'%st.spearmanr(S.report,S.year)[0])
print('   estimated filing year: min %d, median %d, max %d'%(S.filed.min(),S.filed.median(),S.filed.max()))
q={k:float((S.lag>=k).mean()*100) for k in (1,5,10,20)}; print('   %% of reports filed at least N years after the event (estimate):',{k:round(v,1) for k,v in q.items()},'| median lag %.0f years'%S.lag.median()); OUT['filing']=dict(lag_share=q,median_lag=float(S.lag.median()),before1995=float((S.year<1995).mean()*100))
print('   %% of reports with event year before 1995: %.1f'%OUT['filing']['before1995'])
ptest(S[S.lag<=2],'reports filed within 2 years of the event (estimate)')
S['fdec']=(S.filed//10*10).astype(int); T=S.copy(); T['dec']=T.fdec; 
# ---- E. intervals for null results
print('\n== E. Intervals for results reported as none detected')
REG={'Pacific':['Washington','Oregon','California'],'Rockies':['Idaho','Montana','Wyoming','Colorado','Utah'],'Upper Midwest':['Minnesota','Wisconsin','Michigan'],'Ohio Valley':['Ohio','Pennsylvania','West Virginia','Kentucky','Indiana','Illinois'],'South Central':['Texas','Oklahoma','Arkansas','Louisiana'],'Southeast':['Florida','Georgia','Alabama','Tennessee','North Carolina','South Carolina','Mississippi','Virginia']}
OUT['seasonal']={}
def shift(dd,nb_=2000):
    yv=(dd.lat-dd.groupby('state').lat.transform('mean')).values*69; s=(dd.season=='Summer').values; o=yv[s].mean()-yv[~s].mean()
    bs=[]; n=len(yv)
    for _ in range(nb_):
        i=rng.integers(0,n,n); bs.append(yv[i][s[i]].mean()-yv[i][~s[i]].mean())
    nul=np.array([yv[q].mean()-yv[~q].mean() for q in (rng.permutation(s) for _ in range(5000))])
    return o,np.percentile(bs,2.5),np.percentile(bs,97.5),(np.abs(nul)>=abs(o)).mean(),n
for name,sts in list(REG.items())+[('All 48 states',list(B.state.unique()))]:
    dd=B[B.state.isin(sts)&B.season.isin(['Summer','Winter'])]; r=shift(dd); OUT['seasonal'][name]=[float(x) for x in r]
    print('   %-15s summer minus winter %.1f miles north (95%% %.1f to %.1f), p %.3f, reports %d'%(name,*r))
def fisher(r,n): zz=np.arctanh(r); se=1/np.sqrt(n-3); return np.tanh(zz-1.96*se),np.tanh(zz+1.96*se)
bs_=B.copy(); bs_['latc']=bs_.lat-bs_.groupby('state').lat.transform('mean'); r1=st.spearmanr(bs_.year,bs_.latc)
slope=np.polyfit(bs_.year,bs_.latc*69,1)[0]; bsl=[np.polyfit(bs_.year.values[i],bs_.latc.values[i]*69,1)[0] for i in (rng.integers(0,len(bs_),len(bs_)) for _ in range(2000))]
print('   drift north within states: rho %.3f (95%% %.3f to %.3f); slope %.2f miles per decade (95%% %.2f to %.2f)'%(r1[0],*fisher(r1[0],len(bs_)),slope*10,np.percentile(bsl,2.5)*10,np.percentile(bsl,97.5)*10))
OUT['drift']=dict(rho=float(r1[0]),ci=[float(x) for x in fisher(r1[0],len(bs_))],miles_per_decade=float(slope*10),ci_miles=[float(np.percentile(bsl,2.5)*10),float(np.percentile(bsl,97.5)*10)])
lo,hi=fisher(0.172,44); mde=np.tanh((1.96+0.84)/np.sqrt(41)); print('   bears: rho 0.172, 95%% %.2f to %.2f; smallest correlation detectable with 80%% power at 44 states %.2f'%(lo,hi,mde)); OUT['bears_ci']=[float(lo),float(hi),float(mde)]
from scipy.stats import ncx2, chi2
crit=chi2.ppf(.95,7); lam=next(l for l in np.arange(1,40,.01) if ncx2.sf(crit,7,l)>=.8); nm=round(318/0.131); print('   moon: with about %d reports, 80%% power for effect size w %.3f (phase shares differing by roughly %.1f points from 12.5%%)'%(nm,np.sqrt(lam/nm),100*np.sqrt(lam/nm)*np.sqrt(1/8)/np.sqrt(2)*np.sqrt(2)*0.354/0.354)); OUT['moon_power']=[int(nm),float(np.sqrt(lam/nm))]
# ---- F. Foxon-style state model
print('\n== F. State model in the style of Foxon (2024)')
fx=pd.read_excel('/home/claude/base_data/foxon/Data.xlsx'); print('   columns:',fx.columns.tolist()); fx=fx[fx.Abbreviation.astype(str).str.startswith('US-')].copy(); fx['ab']=fx.Abbreviation.str[3:]
ct=pd.read_csv(C+'county_model_table.csv',dtype={'fips':str}); s=ct.groupby('state_abbr').agg(obs=('bfro','sum')).reset_index().merge(fx,left_on='state_abbr',right_on='ab'); s=s.dropna(subset=['Black_Bear_Population'])
s['bears_k']=s.Black_Bear_Population/1000; OUT['foxon']={}
for lab,Xs in [('linear terms: bears, people, forest',pd.DataFrame({'bears_k':s.bears_k,'pop_100k':s.Human_Population/1e5,'forest_10k':s.Forest_Area_Square_km/1e4})),('log people and log forest',pd.DataFrame({'bears_k':s.bears_k,'lpop':np.log(s.Human_Population),'lfor':np.log(s.Forest_Area_Square_km.clip(lower=1))}))]:
    Xs=sm.add_constant(Xs); pm=sm.Poisson(s.obs,Xs).fit(disp=0); nbm=sm.NegativeBinomial(s.obs,Xs).fit(disp=0,maxiter=500)
    for nm_,mm in [('Poisson',pm),('negative binomial',nbm)]:
        ci=mm.conf_int().loc['bears_k']; print('   %-38s %-18s reports x%.3f per 1,000 bears (95%% %.3f to %.3f), p %.3g, states %d'%(lab,nm_,np.exp(mm.params['bears_k']),np.exp(ci[0]),np.exp(ci[1]),mm.pvalues['bears_k'],len(s)))
        OUT['foxon'][lab+' | '+nm_]=[float(np.exp(mm.params['bears_k'])),float(np.exp(ci[0])),float(np.exp(ci[1])),float(mm.pvalues['bears_k'])]
json.dump(OUT,open(C+'second_pass_part1.json','w'),indent=1)
s_=open(C+'calendar_tests.py').read()
for ln in s_.split('\n'):
    if 'placeholder' in ln and '=' in ln and 'def ' not in ln: print('CAL>',ln[:230])
