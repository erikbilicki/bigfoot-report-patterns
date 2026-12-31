# Run black bear and cougar records through the Bigfoot tests, and add observer effort to the Bigfoot model
# status: failed | started: 2026-12-31T05:39:15.537Z

import sys, os, re, json, warnings, numpy as np, pandas as pd, scipy.stats as st
warnings.filterwarnings('ignore')
C=os.environ['CS_WORKDIR']+'/.cache/'; G=C+'gbif/'
sys.argv=['landcover_model.py', C, '/tmp/unused.json']; exec(open(C+'landcover_model.py').read().split('rows = []')[0])
import statsmodels.api as sm
rng=np.random.default_rng(2028); OUT={}
EX=['decid','everg','mixed','woodwet','marsh','water']
ct=pd.read_csv('/home/claude/county_data/usc/data/us-counties.csv',dtype={'fips':str}); ct['fips']=ct.fips.str.zfill(5); print(ct.columns.tolist()[:12])
namecol=[x for x in ct.columns if x.lower() in('county','name','county_name')][0]; stcol=[x for x in ct.columns if x.lower() in('state','state_name')]
gd=pd.read_csv(G+'gadm_counties.csv')
ABB={'Alabama':'AL','Arizona':'AZ','Arkansas':'AR','California':'CA','Colorado':'CO','Connecticut':'CT','Delaware':'DE','District of Columbia':'DC','Florida':'FL','Georgia':'GA','Idaho':'ID','Illinois':'IL','Indiana':'IN','Iowa':'IA','Kansas':'KS','Kentucky':'KY','Louisiana':'LA','Maine':'ME','Maryland':'MD','Massachusetts':'MA','Michigan':'MI','Minnesota':'MN','Mississippi':'MS','Missouri':'MO','Montana':'MT','Nebraska':'NE','Nevada':'NV','New Hampshire':'NH','New Jersey':'NJ','New Mexico':'NM','New York':'NY','North Carolina':'NC','North Dakota':'ND','Ohio':'OH','Oklahoma':'OK','Oregon':'OR','Pennsylvania':'PA','Rhode Island':'RI','South Carolina':'SC','South Dakota':'SD','Tennessee':'TN','Texas':'TX','Utah':'UT','Vermont':'VT','Virginia':'VA','Washington':'WA','West Virginia':'WV','Wisconsin':'WI','Wyoming':'WY'}
def norm(s):
    s=str(s).lower().replace('saint ','st ').replace('st. ','st ').replace('ste. ','ste ').replace('sainte ','ste ')
    s=re.sub(r' (county|parish|city and borough|borough|census area|municipality)$','',s); s=re.sub(r"[^a-z ]",'',s); return re.sub(r'\s+','',s)
ct['key']=ct.state_abbr+'|'+ct[namecol].map(norm); gd['abb']=gd.state.map(ABB); gd=gd.dropna(subset=['abb']).copy(); gd['key']=gd.abb+'|'+gd.county.map(norm)
dup=ct.key.duplicated(keep=False); m=gd.merge(ct.loc[~dup,['key','fips']],on='key',how='left')
# city/county twins (Virginia etc.): try name + 'city'
miss=m.fips.isna(); print('GADM units in 48 states + DC',len(m),'| matched by name',(~miss).sum(),'| unmatched',miss.sum()); print(m[miss].groupby('abb').size().sort_values(ascending=False).head(8).to_dict())
g2f=m.dropna(subset=['fips']).drop_duplicates('gid').set_index('gid').fips
def cnt(tag):
    f=pd.read_csv(G+'facet_%s.csv'%tag); f=f[f.gid.str.count(r'\.')==2]; f['fips']=f.gid.map(g2f); print(tag,'records in level-2 units',int(f.n.sum()),'| placed in model counties',int(f.dropna(subset=['fips']).n.sum())); return f.dropna(subset=['fips']).groupby('fips').n.sum()
for tag,col in [('inat_all','eff'),('inat_to2021','eff21'),('bear','bear'),('cougar','cougar')]: d[col]=cnt(tag).reindex(d.index).fillna(0)
d['leff']=np.log1p(d.eff); print('counties in model',len(d),'| with zero iNaturalist records',int((d.eff==0).sum()),'| median records',d.eff.median())
def run(y,dd,extra,tag,show):
    X=design(dd,extra); 
    if 'leff' in extra: X['leff']=z(dd.leff)
    mm=fit(y.loc[dd.index],X); ci=mm.conf_int(); r={}
    for v in show:
        if v in mm.params: r[v]=[float(np.exp(mm.params[v])),float(np.exp(ci.loc[v,0])),float(np.exp(ci.loc[v,1])),float(mm.pvalues[v])]
    print('\n%s | counties %d, records %d, AIC %.1f'%(tag,len(dd),y.loc[dd.index].sum(),mm.aic))
    for v,x in r.items(): print('   %-10s %.2f (%.2f to %.2f) p %.2g'%(v,*x))
    r['aic']=float(mm.aic); r['n']=int(len(dd)); r['records']=int(y.loc[dd.index].sum()); OUT[tag]=r; return mm
_design=design
def design(dd,extra,fe=True):
    X=_design(dd,[e for e in extra if e!='leff'],fe); return X
SHOW=['pop','land']+EX+['leff']
print('\n== 1. Bigfoot county model with and without observer effort')
run(d.bfro,d,EX,'Bigfoot',SHOW); run(d.bfro,d,EX+['leff'],'Bigfoot + effort',SHOW)
print('\n== 2. Known animals through the same county model (states with 20+ records)')
for sp in ['bear','cougar']:
    stt=d.groupby('state_abbr')[sp].sum(); keep=stt[stt>=20].index; dd=d[d.state_abbr.isin(keep)]; print(sp,'states kept',len(keep))
    try: run(d[sp],dd,EX,sp,SHOW); run(d[sp],dd,EX+['leff'],sp+' + effort',SHOW)
    except Exception as e: print('  model failed:',type(e).__name__,str(e)[:100])
print('\n== 3. Does Bigfoot follow known-animal range?')
def partial(x,y,Z):
    R=st.rankdata; Zr=np.c_[np.ones(len(x)),*[R(q) for q in Z]]; rx=R(x)-Zr@np.linalg.lstsq(Zr,R(x),rcond=None)[0]; ry=R(y)-Zr@np.linalg.lstsq(Zr,R(y),rcond=None)[0]
    r=np.corrcoef(rx,ry)[0,1]; df=len(x)-2-len(Z); return r,2*st.t.sf(abs(r*np.sqrt(df/(1-r*r))),df)
Z=[d.population_2020,d.land_area_sqmi,d.forest,d.eff]
for a,b in [('bfro','bear'),('bfro','cougar'),('bear','cougar')]:
    r0=st.spearmanr(d[a],d[b]); r1=partial(d[a].values,d[b].values,Z); print('   %s vs %s by county: raw rho %.3f (p %.2g); after population, land, forest and effort %.3f (p %.2g)'%(a,b,r0[0],r0[1],r1[0],r1[1])); OUT['corr_%s_%s'%(a,b)]=[float(r0[0]),float(r0[1]),float(r1[0]),float(r1[1])]
fx=pd.read_excel('/home/claude/base_data/foxon/Data.xlsx'); fx=fx[fx.Abbreviation.astype(str).str.startswith('US-')].copy(); fx['ab']=fx.Abbreviation.str[3:]; nob=fx[fx.Black_Bear_Population==0].ab.tolist(); print('   states listed with no bears by Foxon:',nob)
sh=lambda col:100*d[d.state_abbr.isin(nob)][col].sum()/d[col].sum()
print('   share of records in those states: Bigfoot %.1f%%, bear records %.2f%%, cougar %.2f%%, all iNaturalist %.1f%%, people %.1f%%'%(sh('bfro'),sh('bear'),sh('cougar'),sh('eff'),sh('population_2020'))); OUT['no_bear_states']=dict(states=nob,bigfoot=float(sh('bfro')),bear=float(sh('bear')),cougar=float(sh('cougar')),inat=float(sh('eff')),people=float(sh('population_2020')))
zb=(d.bear==0); zc=(d.cougar==0)
print('   counties with no bear record: %d of %d; they hold %.1f%% of Bigfoot reports and %.1f%% of people'%(zb.sum(),len(d),100*d.bfro[zb].sum()/d.bfro.sum(),100*d.population_2020[zb].sum()/d.population_2020.sum()))
# concentration: share of records in the top 5% of counties
top=lambda col:100*d[col].sort_values(ascending=False).head(int(len(d)*0.05)).sum()/d[col].sum()
print('   share of records in the top 5%% of counties: Bigfoot %.1f%%, bear %.1f%%, cougar %.1f%%, people %.1f%%'%(top('bfro'),top('bear'),top('cougar'),top('population_2020'))); OUT['top5']=dict(bigfoot=float(top('bfro')),bear=float(top('bear')),cougar=float(top('cougar')),people=float(top('population_2020')))
OUT['zero_bear_counties']=dict(n=int(zb.sum()),bigfoot_share=float(100*d.bfro[zb].sum()/d.bfro.sum()),people_share=float(100*d.population_2020[zb].sum()/d.population_2020.sum()))
print('\n== 4. Calendar and seasonal shift for known animals')
for sp in ['bear','cougar']:
    p=pd.read_csv(G+'points_%s.csv'%sp); p['dt']=pd.to_datetime(p.date.astype(str).str[:10],errors='coerce'); p=p.dropna(subset=['dt','lat']); p['wd']=p.dt.dt.dayofweek; p['mo']=p.dt.dt.month; p['st']=p.gid.astype(str).str.extract(r'^(USA\.\d+)_')[0]
    wd=p.wd.value_counts().sort_index(); chi=st.chisquare(wd.values); mo=p.mo.value_counts(normalize=True).sort_index()*100
    q=p[p.mo.isin([6,7,8,12,1,2])&p.st.notna()].copy(); q['s']=q.mo.isin([6,7,8]); yv=((q.lat-q.groupby('st').lat.transform('mean'))*69).values; s=q.s.values; o=yv[s].mean()-yv[~s].mean()
    nul=np.array([yv[k].mean()-yv[~k].mean() for k in (rng.permutation(s) for _ in range(2000))]); bs=[]
    for _ in range(1000):
        i=rng.integers(0,len(yv),len(yv)); bs.append(yv[i][s[i]].mean()-yv[i][~s[i]].mean())
    r=dict(n=int(len(p)),saturday=float(100*(p.wd==5).mean()),weekend=float(100*(p.wd>=5).mean()),p_weekday=float(chi.pvalue),peak_month=int(mo.idxmax()),peak_share=float(mo.max()),october=float(mo.get(10,0)),winter_share=float(mo.reindex([12,1,2]).sum()),shift=float(o),shift_lo=float(np.percentile(bs,2.5)),shift_hi=float(np.percentile(bs,97.5)),shift_p=float((np.abs(nul)>=abs(o)).mean()),shift_n=int(len(q)),years=[int(p.dt.dt.year.quantile(.05)),int(p.dt.dt.year.max())])
    print('   %s: dated records %d (5th percentile year %d, latest %d) | Saturday %.1f%% | Sat+Sun %.1f%% (weekday p %.2g) | peak month %d at %.1f%% | October %.1f%% | Dec-Feb %.1f%%'%(sp,r['n'],r['years'][0],r['years'][1],r['saturday'],r['weekend'],r['p_weekday'],r['peak_month'],r['peak_share'],r['october'],r['winter_share']))
    print('      summer minus winter, miles north within states: %.1f (95%% %.1f to %.1f), p %.3f, records %d'%(o,r['shift_lo'],r['shift_hi'],r['shift_p'],r['shift_n'])); OUT['calendar_'+sp]=r
json.dump(OUT,open(C+'gbif/positive_control.json','w'),indent=1)
d[['state_abbr','bfro','bear','cougar','eff','eff21']].to_csv(C+'gbif/county_counts.csv')
