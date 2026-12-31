# Rerun the known-animal county models and save all known-animal results as one table
# status: succeeded | started: 2026-12-31T05:42:49.546Z

import sys, os, re, json, warnings, numpy as np, pandas as pd, scipy.stats as st
warnings.filterwarnings('ignore')
C=os.environ['CS_WORKDIR']+'/.cache/'; G=C+'gbif/'; R='/home/claude/results/'
sys.argv=['landcover_model.py', C, '/tmp/unused.json']; exec(open(C+'landcover_model.py').read().split('rows = []')[0])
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
d['leff']=np.log1p(d.eff); rows=[]
def add(group,label,value,expected,n,p,reading): rows.append(dict(id='ka-%02d'%(len(rows)+1),group=group,label=label,value=None if value is None else round(float(value),3),expected=None if expected is None else round(float(expected),3),n=None if n is None else int(n),p=None if p is None else float(p),reading=reading))
def run(y,dd,eff,tag):
    X=design(dd,EX)
    if eff: X['leff']=z(dd.leff)
    mm=fit(y.loc[dd.index],X); ci=mm.conf_int()
    for v in ['pop','land']+EX+(['leff'] if eff else []):
        add(tag,LAB.get(v,'Observer effort: all iNaturalist records in the county (log)'),np.exp(mm.params[v]),1,len(dd),mm.pvalues[v],'Records multiply by this per standard deviation, state held fixed; 95%% interval %.2f to %.2f; %d records'%(np.exp(ci.loc[v,0]),np.exp(ci.loc[v,1]),y.loc[dd.index].sum()))
    return mm
run(d.bfro,d,False,'Bigfoot reports, county model'); mB=run(d.bfro,d,True,'Bigfoot reports, county model with observer effort')
for sp,nm in [('bear','Black bear records'),('deer','White-tailed deer records'),('coyote','Coyote records'),('cougar','Cougar records')]:
    stt=d.groupby('state_abbr')[sp].sum(); dd=d[d.state_abbr.isin(stt[stt>=20].index)]
    try: run(d[sp],dd,False,nm+', county model (states with 20+ records)')
    except Exception as e: print(sp,'model failed',type(e).__name__)
for r in rows:
    if 'forest share' in r['label'] or 'wetlands' in r['label'] or 'water' in r['label'] or 'effort' in r['label'].lower() or r['label'].startswith('Population'): print('%-62s %-40s %.2f p %.2g'%(r['group'][:62],r['label'][:40],r['value'],r['p']))
nob=['DE','IL','IN','IA','KS','NE','ND','SD']; rc=json.load(open(G+'range_comparison.json'))
for lab,v in rc.items(): add('How evenly records are spread',lab+': share in the top 5% of counties, %',v['top5'],rc['People']['top5'],v['total'],None,'Expected column holds the same share for people; eight states listed with no bears hold %.2f%% of these records; %.1f%% of counties have none'%(v['no_bear_states'],v['zero_counties']))
def partial(x,y,Z):
    Rk=st.rankdata; Zr=np.c_[np.ones(len(x)),*[Rk(q) for q in Z]]; rx=Rk(x)-Zr@np.linalg.lstsq(Zr,Rk(x),rcond=None)[0]; ry=Rk(y)-Zr@np.linalg.lstsq(Zr,Rk(y),rcond=None)[0]
    r=np.corrcoef(rx,ry)[0,1]; df=len(x)-2-len(Z); return r,2*st.t.sf(abs(r*np.sqrt(df/(1-r*r))),df)
Z=[d.population_2020,d.land_area_sqmi,d.forest,d.eff]
for a,b,l in [('bfro','bear','Bigfoot reports against black bear records'),('bfro','cougar','Bigfoot reports against cougar records'),('bfro','deer','Bigfoot reports against deer records'),('bear','cougar','Black bear records against cougar records')]:
    r0=st.spearmanr(d[a],d[b]); r1=partial(d[a].values,d[b].values,Z); add('County agreement after population, land, forest and effort',l,r1[0],r0[0],len(d),r1[1],'Rank correlation after adjustment; expected column holds the raw correlation'); print(l,'raw %.3f adjusted %.3f p %.2g'%(r0[0],r1[0],r1[1]))
cal=json.load(open(G+'calendar_known.json'))
for sp,nm in [('bear','Black bear records'),('cougar','Cougar records')]:
    v=cal[sp]; add('Calendar and seasonal shift',nm+': Saturday share, %',v['saturday'],14.3,v['n'],v['p_weekday'],'Sunday %.1f%%; p tests all seven days against even; Bigfoot reports 24.2%%'%v['sunday'])
    add('Calendar and seasonal shift',nm+': December to February share, %',v['winter_share'],None,v['n'],None,'Peak month %d with %.1f%% of records'%(v['peak_month'],v['peak_share']))
    add('Calendar and seasonal shift',nm+': summer minus winter, miles north within states',v['shift'],0,v['shift_n'],v['shift_p'],'95%% bootstrap interval %.1f to %.1f; Bigfoot reports -1.3 (-9.4 to 6.2)'%(v['shift_lo'],v['shift_hi']))
meta=[{'label':'Purpose','value':'A positive control: records of known mammals run through the tests used on Bigfoot reports, and an observer-effort measure added to the Bigfoot county model.'},{'label':'Inputs','value':'iNaturalist Research-grade Observations accessed through GBIF.org on 2026-12-31 (https://doi.org/10.15468/ab3s5x, CC BY-NC 4.0): county counts for black bear, cougar, coyote, white-tailed deer and all taxa; dated records for black bear and cougar. BFRO reports 1970 to 2021. 2021 land cover (IPUMS NHGIS, not included).'},{'label':'Note','value':'iNaturalist records date mostly from 2015 on, and follow where its users are. GBIF county units were matched to counties by name; 57 of 3,117 units did not match, 36 of them in Virginia. Model results only.'}]
json.dump({'rows':rows,'meta':meta},open(R+'known_animal_tests.json','w')); print(len(rows))
