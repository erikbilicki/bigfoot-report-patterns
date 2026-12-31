# Rerun the known-animal comparison with effort that excludes the modeled species, a state bootstrap for the differences, and a 2010-on check; saves fourth_pass_tests
# status: succeeded

import sys, os, re, json, time, warnings, numpy as np, pandas as pd, scipy.stats as st
warnings.filterwarnings('ignore')
C=os.environ['CS_WORKDIR']+'/.cache/'; G=C+'gbif/'; R='/home/claude/results/'
sys.argv=['landcover_model.py', C, '/tmp/unused.json']; exec(open(C+'landcover_model.py').read().split('rows = []')[0])
import statsmodels.api as sm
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
rows=[]
def add(group,label,value,expected,n,p,reading): rows.append(dict(id='fp-%02d'%(len(rows)+1),group=group,label=label,value=None if value is None else round(float(value),3),expected=None if expected is None else round(float(expected),3),n=None if n is None else int(n),p=None if p is None else float(p),reading=reading))
def X_of(dd,sp):
    X=design(dd,EX); X['leff']=z(np.log1p((dd.eff-dd[sp]).clip(lower=0))); return X
def fitc(y,X,groups,start=None):
    if start is None: start=np.r_[sm.Poisson(y,X).fit(disp=0,maxiter=200).params.values,0.5]
    return sm.NegativeBinomial(y,X).fit(start_params=start,method='bfgs',maxiter=3000,disp=0,cov_type='cluster',cov_kwds={'groups':groups})
NM={'bear':'Black bear','deer':'White-tailed deer','coyote':'Coyote','cougar':'Cougar'}; COV=[('decid','Deciduous forest'),('everg','Evergreen forest'),('mixed','Mixed forest'),('woodwet','Wooded wetland'),('marsh','Open marsh'),('water','Open water')]
print('== 1. Effort now excludes the modeled species (all iNaturalist records minus that species)'); tab=[]; sets={}; fits={}
for sp in ['bear','deer','coyote','cougar']:
    stt=d.groupby('state_abbr')[sp].sum(); dd=d[d.state_abbr.isin(stt[stt>=20].index)].copy(); sets[sp]=dd; g=pd.factorize(dd.state_abbr)[0]; X=X_of(dd,sp); mb=fitc(dd.bfro,X,g); ms=fitc(dd[sp],X,g); fits[sp]=(mb,ms)
    print('%s: %d counties, %d states; species share of all records in these counties %.3f%%'%(NM[sp],len(dd),dd.state_abbr.nunique(),100*dd[sp].sum()/dd.eff.sum()))
    for v,nm in COV+[('pop','Population (log)'),('leff','Observer effort')]:
        c1=np.exp(mb.conf_int().loc[v]); c2=np.exp(ms.conf_int().loc[v]); print('   %-18s Bigfoot %.2f (%.2f to %.2f)   %s %.2f (%.2f to %.2f)'%(nm,np.exp(mb.params[v]),*c1,sp,np.exp(ms.params[v]),*c2))
        add('Effort excluding the modeled species: Bigfoot against %s'%NM[sp].lower(),nm,np.exp(ms.params[v]),np.exp(mb.params[v]),len(dd),ms.pvalues[v],'Value is the %s multiplier (95%% %.2f to %.2f); expected column is the Bigfoot multiplier on the same counties with the same effort measure (95%% %.2f to %.2f); errors clustered by state'%(NM[sp].lower(),*c2,*c1))
        if v in EX:
            if sp=='bear': tab.append(('Bigfoot reports',nm,float(np.exp(mb.params[v])),float(c1[0]),float(c1[1])))
            tab.append((NM[sp],nm,float(np.exp(ms.params[v])),float(c2[0]),float(c2[1])))
T=pd.DataFrame(tab,columns=['series','cover','value','lo','hi']); T.to_csv(C+'fig_known_animals_v3.csv',index=False)
print('\n== 2. Bigfoot minus bear: bootstrap that resamples states, refitting both models each time')
dd=sets['bear']; mb,ms=fits['bear']; stl=dd.state_abbr.unique(); rng=np.random.default_rng(2032); obs={v:float(ms.params[v]-mb.params[v]) for v in EX}; BS=[]; t0=time.time(); fail=0
idx_by={s:np.where(dd.state_abbr.values==s)[0] for s in stl}; base=design(dd,EX).drop(columns=[c for c in design(dd,EX).columns if c in set(stl)]); base['leff']=z(np.log1p((dd.eff-dd.bear).clip(lower=0)))
for b in range(300):
    pick=rng.choice(stl,len(stl),replace=True); ii=np.concatenate([idx_by[s] for s in pick]); lab=np.concatenate([np.full(len(idx_by[s]),k) for k,s in enumerate(pick)])
    Xb=base.iloc[ii].reset_index(drop=True); FE=pd.get_dummies(pd.Series(lab),drop_first=True,dtype=float); FE.columns=['s%d'%c for c in FE.columns]; Xb=pd.concat([Xb,FE],axis=1); Xb=Xb.loc[:,(Xb.std()>0)|(Xb.columns=='const')]
    try:
        r=[]
        for col in ['bfro','bear']:
            y=dd[col].values[ii]; p0=sm.Poisson(y,Xb).fit(disp=0,maxiter=100); mm=sm.NegativeBinomial(y,Xb).fit(start_params=np.r_[p0.params.values,0.5],method='bfgs',maxiter=600,disp=0); r.append(mm.params)
        BS.append([float(r[1][v]-r[0][v]) for v in EX])
    except Exception as e: fail+=1
    if time.time()-t0>1500: print('stopped for time at',b); break
BS=np.array(BS); print('   bootstrap draws kept %d, failed %d, %.0f s'%(len(BS),fail,time.time()-t0)); np.save(C+'boot_bigfoot_bear_diff.npy',BS)
for k,(v,nm) in enumerate(COV):
    lo,hi=np.percentile(BS[:,k],[2.5,97.5]); pb=2*min((BS[:,k]<=0).mean(),(BS[:,k]>=0).mean()); print('   %-18s bear/Bigfoot ratio %.2f (95%% %.2f to %.2f), bootstrap p %.3f'%(nm,np.exp(obs[v]),np.exp(lo),np.exp(hi),pb))
    add('Bigfoot against black bear: ratio of land cover multipliers, state bootstrap',nm,np.exp(obs[v]),1,len(BS),min(1,pb),'Bear multiplier divided by Bigfoot multiplier; 95%% interval %.2f to %.2f from %d resamples of states with both models refitted; 1 means equal'%(np.exp(lo),np.exp(hi),len(BS)))
print('\n== 3. Bigfoot reports dated 2010 to 2021 only, against bear records')
B=pd.read_csv('/home/claude/build/bfro_sightings.csv'); B=B[(B.year>=1970)&(B.year<=2021)].copy(); B['ab']=B.state.map(st2); B['key']=B.ab+'|'+B.county.map(norm); kf=ct.loc[~ct.key.duplicated(keep=False)].set_index('key').fips
B['fips']=B.key.map(kf); print('   reports matched to a county by name: %d of %d'%(B.fips.notna().sum(),len(B))); allc=B.groupby('fips').size().reindex(d.index).fillna(0); print('   check against model counts: correlation %.3f, totals %d vs %d'%(np.corrcoef(allc,d.bfro)[0,1],allc.sum(),d.bfro.sum()))
d['bf10']=B[B.year>=2010].groupby('fips').size().reindex(d.index).fillna(0); dd=sets['bear'].copy(); dd['bf10']=d.bf10.reindex(dd.index); g=pd.factorize(dd.state_abbr)[0]; X=X_of(dd,'bear'); m10=fitc(dd.bf10,X,g); print('   Bigfoot reports 2010 to 2021 in these %d counties: %d (all years %d)'%(len(dd),dd.bf10.sum(),dd.bfro.sum()))
for v,nm in COV:
    c=np.exp(m10.conf_int().loc[v]); ca=np.exp(fits['bear'][0].conf_int().loc[v]); print('   %-18s 2010 on %.2f (%.2f to %.2f) | all years %.2f (%.2f to %.2f) | bear %.2f'%(nm,np.exp(m10.params[v]),*c,np.exp(fits['bear'][0].params[v]),*ca,np.exp(fits['bear'][1].params[v])))
    add('Bigfoot reports dated 2010 to 2021 only',nm,np.exp(m10.params[v]),np.exp(fits['bear'][0].params[v]),len(dd),m10.pvalues[v],'95%% interval %.2f to %.2f, clustered by state; expected column is the multiplier for all years; %d reports from 2010 on'%(*c,dd.bf10.sum()))
meta=[{'label':'Purpose','value':'Checks after the second ChatGPT review: observer effort recomputed without the species being modeled, a state bootstrap for the Bigfoot against black bear differences, and the Bigfoot model on reports dated 2010 to 2021.'},{'label':'Inputs','value':'BFRO reports 1970 to 2021; county table; 2021 land cover shares (IPUMS NHGIS, not included); iNaturalist records through GBIF (not included).'},{'label':'Note','value':'Model results only. No source rows are included.'}]
json.dump({'rows':rows,'meta':meta},open(R+'fourth_pass_tests.json','w')); print(len(rows),'rows saved')
