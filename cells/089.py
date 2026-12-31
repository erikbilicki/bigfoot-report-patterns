# Compare Missouri confirmed mountain lions and North Carolina bear harvest with Bigfoot reports by county
# status: failed

import sys, os, re, json, warnings, numpy as np, pandas as pd, scipy.stats as st
warnings.filterwarnings('ignore')
C=os.environ['CS_WORKDIR']+'/.cache/'; A=C+'agency/'; G=C+'gbif/'; R='/home/claude/results/'
sys.argv=['landcover_model.py', C, '/tmp/unused.json']; exec(open(C+'landcover_model.py').read().split('rows = []')[0])
import statsmodels.api as sm, pypdfium2 as pdfium
def norm(s):
    s=str(s).lower().replace('saint ','st ').replace('st. ','st ').replace('ste. ','ste ').replace('sainte ','ste ')
    s=re.sub(r' (county|parish)$','',s); s=re.sub(r"[^a-z ]",'',s); return re.sub(r'\s+','',s)
d['key']=d.state_abbr+'|'+d.county.map(norm)
gd=pd.read_csv(G+'gadm_counties.csv'); st2=dict(zip(c.state,c.state_abbr)) if 'state' in c.columns else {}
rows=[]
def add(group,label,value,expected,n,p,reading): rows.append(dict(id='ag-%02d'%(len(rows)+1),group=group,label=label,value=None if value is None else round(float(value),3),expected=None if expected is None else round(float(expected),3),n=None if n is None else int(n),p=None if p is None else float(p),reading=reading))
def partial(x,y,Z):
    Rk=st.rankdata; Zr=np.c_[np.ones(len(x)),*[Rk(q) for q in Z]]; rx=Rk(x)-Zr@np.linalg.lstsq(Zr,Rk(x),rcond=None)[0]; ry=Rk(y)-Zr@np.linalg.lstsq(Zr,Rk(y),rcond=None)[0]
    r=np.corrcoef(rx,ry)[0,1]; df=len(x)-2-len(Z); return r,2*st.t.sf(abs(r*np.sqrt(df/(1-r*r))),df)
# ================= Missouri
print('== Missouri: confirmed mountain lions')
m=pd.read_csv(A+'mo_mountain_lion_confirmed.csv'); m['dt']=pd.to_datetime(m.Sighting_Date,unit='ms'); m['cdt']=pd.to_datetime(m.Confirmation_Date,unit='ms')
print('records',len(m),'| sighting dates',m.dt.min().date(),'to',m.dt.max().date(),'| counties',m.County.nunique()); print('evidence:',m.Evidence.value_counts().head(8).to_dict())
m['key']='MO|'+m.County.map(norm); mo=d[d.state_abbr=='MO'].copy(); cc=m.groupby('key').size(); un=sorted(set(cc.index)-set(mo.key)); print('county names not matched:',un)
mo['cougar']=mo.key.map(cc).fillna(0); print('Missouri counties',len(mo),'| Bigfoot reports',int(mo.bfro.sum()),'| confirmed cougars placed',int(mo.cougar.sum()))
print('counties with a confirmed cougar %d, with a Bigfoot report %d, with both %d, with neither %d'%((mo.cougar>0).sum(),(mo.bfro>0).sum(),((mo.cougar>0)&(mo.bfro>0)).sum(),((mo.cougar==0)&(mo.bfro==0)).sum()))
r0=st.spearmanr(mo.bfro,mo.cougar); r1=partial(mo.bfro.values,mo.cougar.values,[mo.population_2020,mo.land_area_sqmi,mo.forest]); print('Bigfoot vs confirmed cougar by county: raw rho %.3f (p %.3g); after population, land and forest %.3f (p %.3g)'%(r0[0],r0[1],r1[0],r1[1]))
add('Missouri: confirmed mountain lions against Bigfoot reports','County rank correlation, raw',r0[0],0,len(mo),r0[1],'%d confirmed mountain lion records (Missouri Department of Conservation) and %d BFRO reports across %d counties'%(mo.cougar.sum(),mo.bfro.sum(),len(mo)))
add('Missouri: confirmed mountain lions against Bigfoot reports','County rank correlation after population, land and forest',r1[0],0,len(mo),r1[1],'Rank regression on population, land area and forest share')
for col,lab in [('bfro','Bigfoot reports'),('cougar','Confirmed mountain lions')]:
    X=sm.add_constant(pd.DataFrame({'pop':z(np.log(mo.population_2020)),'land':z(np.log(mo.land_area_sqmi)),'forest':z(np.sqrt(mo.forest))}))
    try:
        p0=sm.Poisson(mo[col],X).fit(disp=0); mm=sm.NegativeBinomial(mo[col],X).fit(start_params=np.r_[p0.params.values,0.5],method='bfgs',maxiter=2000,disp=0); ci=mm.conf_int()
        for v,vl in [('pop','Population (log)'),('forest','Forest share')]:
            print('   %-26s %-18s %.2f (%.2f to %.2f) p %.3g'%(lab,vl,np.exp(mm.params[v]),np.exp(ci.loc[v,0]),np.exp(ci.loc[v,1]),mm.pvalues[v]))
            add('Missouri county model',lab+': '+vl,np.exp(mm.params[v]),1,len(mo),mm.pvalues[v],'Records multiply by this per standard deviation, with population, land area and forest share in the model; 95%% interval %.2f to %.2f'%(np.exp(ci.loc[v,0]),np.exp(ci.loc[v,1])))
    except Exception as e: print(lab,'model failed',type(e).__name__)
wd=m.dt.dt.dayofweek; chi=st.chisquare(wd.value_counts().reindex(range(7),fill_value=0).values); print('weekday of sighting: Saturday %.1f%%, Sat+Sun %.1f%% (p %.2f across seven days) | photo or video evidence %.0f%%'%(100*(wd==5).mean(),100*(wd>=5).mean(),chi.pvalue,100*m.Evidence.str.contains('Photo|Video',case=False).mean()))
add('Missouri: confirmed mountain lions, calendar','Saturday share of sighting dates, %',100*(wd==5).mean(),14.3,len(m),chi.pvalue,'Sat+Sun %.1f%%; p tests all seven days against even; %.0f%% of confirmations rest on photo or video, mostly game cameras'%(100*(wd>=5).mean(),100*m.Evidence.str.contains('Photo|Video',case=False).mean()))
mon=m.dt.dt.month.value_counts(normalize=True).sort_index()*100; print('month shares %:',mon.round(1).to_dict()); print('by period:',m.groupby(pd.cut(m.dt.dt.year,[1990,2009,2014,2019,2027])).size().to_dict())
top=mo.sort_values('cougar',ascending=False).head(6)[['county','cougar','bfro','forest']]; print(top.round(1).to_string())
lag=(m.cdt-m.dt).dt.days; print('days from sighting to confirmation: median %.0f, 90th percentile %.0f'%(lag.median(),lag.quantile(.9)))
B=pd.read_csv('/home/claude/build/bfro_sightings.csv'); B=B[(B.year>=1970)&(B.year<=2021)]; bm=B[B.state=='Missouri']; print('Missouri BFRO reports',len(bm),'| class',bm.cls.value_counts().to_dict(),'| 1994 on',int((bm.year>=1994).sum()))
add('Missouri: confirmed mountain lions against Bigfoot reports','Records since 1994: confirmed mountain lions',len(m),int((bm.year>=1994).sum()),None,None,'Expected column holds BFRO reports dated 1994 to 2021 in Missouri. The agency states that it investigates hundreds of mountain lion reports a year and that under 1% are confirmed')
# ================= North Carolina
print('\n== North Carolina: bear harvest by county')
def parse(fn,zone):
    t=pdfium.PdfDocument(fn)[0].get_textpage().get_text_range(); out={}
    for ln in t.replace('\r','').split('\n'):
        tok=ln.replace(',','').split()
        if len(tok)<33 or not tok[-1].isdigit(): continue
        k=next((i for i,x in enumerate(tok) if x.isdigit()),None); name=' '.join(tok[:k]); nums=tok[k:]
        if not name or name.lower().startswith(('county','total','cbmu','mbmu')): continue
        vals=[x for x in nums if not x.endswith('%')]
        if zone and len(vals)==32: vals=vals[1:]
        if len(vals)!=31: continue
        yr=list(map(int,vals[:30])); tot=int(vals[30])
        if sum(yr)!=tot: print('   sum mismatch',name,sum(yr),tot); continue
        out[name]=yr
    return pd.DataFrame(out,index=range(1996,2026)).T
h=pd.concat([parse(A+'nc_5270.pdf',True),parse(A+'nc_5271.pdf',False)]); print('counties parsed',len(h),'| harvest 1996-2025',int(h.values.sum()),'(agency totals: coastal 54,020 + mountain 33,109 = 87,129)')
nc=d[d.state_abbr=='NC'].copy(); h.index=['NC|'+norm(x) for x in h.index]; print('names not matched:',sorted(set(h.index)-set(nc.key)))
nc['harvest']=nc.key.map(h.sum(1)).fillna(0); nc['harvest15']=nc.key.map(h.loc[:,2015:2025].sum(1)).fillna(0)
fb=pd.read_csv(G+'facet_bear.csv'); fb=fb[fb.gid.str.count(r'\.')==2]; g=gd[gd.state=='North Carolina'].copy(); g['key']='NC|'+g.county.map(norm); fb=fb.merge(g[['gid','key']],on='gid'); nc['inat_bear']=nc.key.map(fb.groupby('key').n.sum()).fillna(0)
print('NC counties',len(nc),'| with harvest',int((nc.harvest>0).sum()),'| iNaturalist bear records',int(nc.inat_bear.sum()),'| Bigfoot reports',int(nc.bfro.sum()))
r=st.spearmanr(nc.harvest15,nc.inat_bear); print('bear harvest 2015-2025 vs iNaturalist bear records by county: rho %.3f (p %.3g)'%(r[0],r[1])); add('North Carolina: bear harvest by county','iNaturalist bear records against harvest 2015 to 2025',r[0],0,len(nc),r[1],'Rank correlation across counties; checks the photo-platform bear records against the agency count (%d harvested bears, %d records)'%(nc.harvest15.sum(),nc.inat_bear.sum()))
Z=[nc.population_2020,nc.land_area_sqmi,nc.forest]
for a,b,l in [('bfro','harvest','Bigfoot reports against bear harvest 1996 to 2025'),('bfro','inat_bear','Bigfoot reports against iNaturalist bear records')]:
    r0=st.spearmanr(nc[a],nc[b]); r1=partial(nc[a].values,nc[b].values,Z); print('%s: raw rho %.3f (p %.3g); after population, land and forest %.3f (p %.3g)'%(l,r0[0],r0[1],r1[0],r1[1])); add('North Carolina: bear harvest by county',l,r1[0],r0[0],len(nc),r1[1],'Rank correlation after population, land and forest; expected column holds the raw correlation')
zb=nc.harvest==0; print('counties with no bear harvest in 30 years: %d; they hold %.1f%% of NC Bigfoot reports and %.1f%% of NC people'%(zb.sum(),100*nc.bfro[zb].sum()/nc.bfro.sum(),100*nc.population_2020[zb].sum()/nc.population_2020.sum()))
add('North Carolina: bear harvest by county','Share of Bigfoot reports in counties with no bear harvest, %',100*nc.bfro[zb].sum()/nc.bfro.sum(),100*nc.population_2020[zb].sum()/nc.population_2020.sum(),int(zb.sum()),None,'Expected column holds the share of North Carolina people in those counties; n is the number of such counties. Piedmont unit counties (743 bears, under 1% of the harvest) are counted as none')
meta=[{'label':'Purpose','value':'Agency records of known animals set beside Bigfoot reports: confirmed mountain lions in Missouri and bear harvest by county in North Carolina.'},{'label':'Inputs','value':'Missouri Department of Conservation, Confirmed Mountain Lion Sightings map service (read 2026-12-31); North Carolina Wildlife Resources Commission, Coastal and Mountain Bear Harvest 1996-2025 tables; BFRO reports 1970 to 2021; iNaturalist bear records through GBIF.'},{'label':'Note','value':'Model results and county-level comparisons only. Piedmont unit harvest by county was not in the tables read.'}]
json.dump({'rows':rows,'meta':meta},open(R+'agency_tests.json','w')); print(len(rows),'rows saved')
