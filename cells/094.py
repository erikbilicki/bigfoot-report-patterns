# Rerun the known-animal comparisons with observer effort and state-clustered errors
# status: succeeded

import sys, os, re, json, warnings, numpy as np, pandas as pd, scipy.stats as st
warnings.filterwarnings('ignore')
C=os.environ['CS_WORKDIR']+'/.cache/'; G=C+'gbif/'; A=C+'agency/'; R='/home/claude/results/'
sys.argv=['landcover_model.py', C, '/tmp/unused.json']; exec(open(C+'landcover_model.py').read().split('rows = []')[0])
import statsmodels.api as sm
from statsmodels.stats.multitest import multipletests
EX=['decid','everg','mixed','woodwet','marsh','water']
ct=pd.read_csv('/home/claude/county_data/usc/data/us-counties.csv',dtype={'fips':str}); ct['fips']=ct.fips.str.zfill(5); ct=ct[~ct.state_abbr.isin(['AK','HI','PR'])]
gd=pd.read_csv(G+'gadm_counties.csv'); st2=dict(zip(ct.state,ct.state_abbr))
def norm(s):
    s=str(s).lower().replace('saint ','st ').replace('st. ','st ').replace('ste. ','ste ').replace('sainte ','ste ')
    s=re.sub(r' (county|parish|city and borough|borough|census area|municipality)$','',s); s=re.sub(r"[^a-z ]",'',s); return re.sub(r'\s+','',s)
ct['key']=ct.state_abbr+'|'+ct.county.map(norm); gd['abb']=gd.state.map(st2); gd=gd.dropna(subset=['abb']).copy(); gd['key']=gd.abb+'|'+gd.county.map(norm)
m=gd.merge(ct.loc[~ct.key.duplicated(keep=False),['key','fips']],on='key',how='left'); g2f=m.dropna(subset=['fips']).drop_duplicates('gid').set_index('gid').fips
def cnt(tag):
    f=pd.read_csv(G+'facet_%s.csv'%tag); f=f[f.gid.str.count(r'\.')==2]; f['fips']=f.gid.map(g2f); return f.dropna(subset=['fips']).groupby('fips').n.sum()
for tag,col in [('inat_all','eff'),('bear','bear'),('cougar','cougar'),('coyote','coyote'),('deer','deer')]: d[col]=cnt(tag).reindex(d.index).fillna(0)
d['leff']=np.log1p(d.eff); d['key']=d.state_abbr+'|'+d.county.map(norm)
rows=[]
def add(group,label,value,expected,n,p,reading): rows.append(dict(id='tp-%02d'%(len(rows)+1),group=group,label=label,value=None if value is None else round(float(value),3),expected=None if expected is None else round(float(expected),3),n=None if n is None else int(n),p=None if p is None else float(p),reading=reading))
def fitc(y,X,groups):
    p0=sm.Poisson(y,X).fit(disp=0,maxiter=200)
    return sm.NegativeBinomial(y,X).fit(start_params=np.r_[p0.params.values,0.5],method='bfgs',maxiter=3000,disp=0,cov_type='cluster',cov_kwds={'groups':groups})
def model(col,dd,extra=EX,eff=True):
    X=design(dd,extra)
    if eff: X['leff']=z(dd.leff)
    return fitc(dd[col],X,pd.factorize(dd.state_abbr)[0])
NM={'bear':'Black bear','deer':'White-tailed deer','coyote':'Coyote','cougar':'Cougar'}
print('== 1. Land cover models on the same counties, effort in every model, errors clustered by state')
for sp in ['bear','deer','coyote','cougar']:
    stt=d.groupby('state_abbr')[sp].sum(); dd=d[d.state_abbr.isin(stt[stt>=20].index)].copy()
    try:
        mb=model('bfro',dd); ms=model(sp,dd)
    except Exception as e: print(sp,'failed',type(e).__name__,e); continue
    print('%s: %d counties in %d states; Bigfoot reports there %d, %s records %d'%(NM[sp],len(dd),dd.state_abbr.nunique(),dd.bfro.sum(),sp,dd[sp].sum()))
    for v in EX+['pop','leff']:
        b1,b2=mb.params[v],ms.params[v]; s1,s2=mb.bse[v],ms.bse[v]; zz=(b2-b1)/np.hypot(s1,s2); pd_=2*st.norm.sf(abs(zz)); c1=np.exp(mb.conf_int().loc[v]); c2=np.exp(ms.conf_int().loc[v]); lab=LAB.get(v,'Observer effort (log all iNaturalist records)')
        print('   %-44s Bigfoot %.2f (%.2f to %.2f)   %s %.2f (%.2f to %.2f)   difference p %.3g'%(lab,np.exp(b1),c1[0],c1[1],sp,np.exp(b2),c2[0],c2[1],pd_))
        add('Same counties, effort adjusted, clustered: Bigfoot against %s'%NM[sp].lower(),lab,np.exp(b2),np.exp(b1),len(dd),pd_,'Value is the %s multiplier (95%% %.2f to %.2f, p %.2g); expected column is the Bigfoot multiplier on the same counties (95%% %.2f to %.2f, p %.2g); p column tests whether the two differ, treating the two fits as independent'%(NM[sp].lower(),c2[0],c2[1],ms.pvalues[v],c1[0],c1[1],mb.pvalues[v]))
print('\n== 2. County rank correlations after population, land, forest and effort (all pairs)')
def partial(x,y,Z):
    Rk=st.rankdata; Zr=np.c_[np.ones(len(x)),*[Rk(q) for q in Z]]; rx=Rk(x)-Zr@np.linalg.lstsq(Zr,Rk(x),rcond=None)[0]; ry=Rk(y)-Zr@np.linalg.lstsq(Zr,Rk(y),rcond=None)[0]
    r=np.corrcoef(rx,ry)[0,1]; df=len(x)-2-len(Z); return r,2*st.t.sf(abs(r*np.sqrt(df/(1-r*r))),df)
def fci(r,n): 
    zz=np.arctanh(r); s=1/np.sqrt(n-3); return np.tanh(zz-1.96*s),np.tanh(zz+1.96*s)
Z=[d.population_2020,d.land_area_sqmi,d.forest,d.eff]
for b in ['bear','cougar','deer','coyote']:
    r0=st.spearmanr(d.bfro,d[b])[0]; r1,p1=partial(d.bfro.values,d[b].values,Z); lo,hi=fci(r1,len(d)-len(Z)); print('   Bigfoot against %-8s raw %.3f, adjusted %.3f (%.3f to %.3f), p %.2g'%(b,r0,r1,lo,hi,p1))
    add('County agreement after population, land, forest and effort','Bigfoot reports against %s records'%NM[b].lower(),r1,r0,len(d),p1,'Rank correlation after adjustment, 95%% interval %.3f to %.3f; expected column holds the raw correlation'%(lo,hi))
print('\n== 3. Seasonal test on black bear records thinned to the Bigfoot sample size')
p=pd.read_csv(G+'points_bear.csv'); p['dt']=pd.to_datetime(p.date.astype(str).str[:10],errors='coerce'); p=p.dropna(subset=['dt','lat']); p['mo']=p.dt.dt.month; p['st']=p.gid.astype(str).str.extract(r'^(USA\.\d+)\.')[0]
q=p[p.mo.isin([6,7,8,12,1,2])&p.st.notna()].copy(); q['s']=q.mo.isin([6,7,8]); rng=np.random.default_rng(2031); lat=q.lat.values; stc=pd.factorize(q.st)[0]; s=q.s.values; res=[]
for _ in range(1000):
    i=rng.choice(len(q),2040,replace=False); df=pd.DataFrame({'lat':lat[i],'st':stc[i],'s':s[i]}); yv=((df.lat-df.groupby('st').lat.transform('mean'))*69).values
    a,b=yv[df.s.values],yv[~df.s.values]
    if len(b)<5: continue
    res.append((a.mean()-b.mean(),st.ttest_ind(a,b,equal_var=False).pvalue,len(b)))
res=np.array(res); det=(res[:,1]<0.05).mean(); print('   records in the full test %d (winter %d); draws of 2,040: median shift %.1f miles (2.5%% to 97.5%%: %.1f to %.1f); detected at p<0.05 in %.0f%% of %d draws; median winter records per draw %d'%(len(q),(~s).sum(),np.median(res[:,0]),*np.percentile(res[:,0],[2.5,97.5]),100*det,len(res),np.median(res[:,2])))
add('Seasonal test on thinned black bear records','Share of 2,040-record draws where the summer-winter shift is detected, %',100*det,None,len(res),None,'Draws from %d dated summer and winter bear records; median shift %.1f miles north (2.5%% to 97.5%% of draws: %.1f to %.1f); Welch test at 0.05; median %d winter records per draw'%(len(q),np.median(res[:,0]),*np.percentile(res[:,0],[2.5,97.5]),np.median(res[:,2])))
B=pd.read_csv('/home/claude/build/bfro_sightings.csv'); print('   BFRO file columns:',list(B.columns))
B=B[(B.year>=1970)&(B.year<=2021)]
print('\n== 4. Headline county models with errors clustered by state')
for tag,extra in [('Forest model',['forest']),('Land cover model',EX)]:
    X=design(d,extra); mu=fit(d.bfro,X); mc=fitc(d.bfro,X,pd.factorize(d.state_abbr)[0]); ci=np.exp(mc.conf_int()); cu=np.exp(mu.conf_int())
    for v in ['pop','land','relief','city']+extra:
        print('   %-18s %-30s %.3f  clustered %.2f to %.2f p %.2g | unclustered %.2f to %.2f p %.2g'%(tag,LAB.get(v,v),np.exp(mc.params[v]),ci.loc[v,0],ci.loc[v,1],mc.pvalues[v],cu.loc[v,0],cu.loc[v,1],mu.pvalues[v]))
        add(tag+', errors clustered by state',LAB.get(v,v),np.exp(mc.params[v]),None,len(d),mc.pvalues[v],'95%% interval %.2f to %.2f clustered by state; %.2f to %.2f and p %.2g without clustering'%(ci.loc[v,0],ci.loc[v,1],cu.loc[v,0],cu.loc[v,1],mu.pvalues[v]))
print('\n== 5. Moon: full moon against the other seven phases')
k,n=342,2420; bt=st.binomtest(k,n,0.125); ci_=bt.proportion_ci(); print('   full moon %d of %d = %.1f%% (95%% %.1f to %.1f) against 12.5%%; p %.3f; times 8 phases %.2f'%(k,n,100*k/n,100*ci_.low,100*ci_.high,bt.pvalue,min(1,8*bt.pvalue)))
add('Moon phase','Full moon share of reports, %',100*k/n,12.5,n,bt.pvalue,'95%% interval %.1f to %.1f; this single phase was picked after seeing all eight, and with eight looks the p is %.2f; the test across all eight phases gives p 0.32'%(100*ci_.low,100*ci_.high,min(1,8*bt.pvalue)))
json.dump({'rows':rows},open(C+'third_pass_part1.json','w')); print(len(rows),'rows kept')
