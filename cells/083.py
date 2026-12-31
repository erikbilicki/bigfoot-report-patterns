# Add two widespread mammals (coyote, white-tailed deer) as range comparisons and save the county results
# status: succeeded | started: 2026-12-31T05:41:08.381Z

import requests, json, os, re, time, numpy as np, pandas as pd
C=os.environ['CS_WORKDIR']+'/.cache/'; G=C+'gbif/'; B='https://api.gbif.org/v1/'; INAT='50c9509d-22c7-4a22-a47d-8c48425ef4a7'
keys={}
for tag,name in [('coyote','Canis latrans'),('deer','Odocoileus virginianus')]:
    m=requests.get(B+'species/match',params={'name':name},timeout=30).json(); keys[tag]=m['usageKey']; print(tag,m['usageKey'],m['matchType'])
    fn=G+'facet_%s.csv'%tag
    if not os.path.exists(fn):
        out=[]; off=0
        while True:
            r=requests.get(B+'occurrence/search',params=dict(country='US',limit=0,facet='gadmGid',facetLimit=1000,facetOffset=off,taxonKey=keys[tag],datasetKey=INAT),timeout=60).json(); cs=r['facets'][0]['counts']; out+=cs
            if len(cs)<1000: break
            off+=1000
        pd.DataFrame(out).rename(columns={'name':'gid','count':'n'}).to_csv(fn,index=False); print(tag,'total',r['count'])
d=pd.read_csv(G+'county_counts.csv',dtype={'fips':str}).set_index('fips') if os.path.exists(G+'county_counts.csv') else None
print('county table saved earlier:',d is not None)
if d is None:
    # rebuild the county table from the facets (same name matching as the model cell)
    ct=pd.read_csv('/home/claude/county_data/usc/data/us-counties.csv',dtype={'fips':str}); ct['fips']=ct.fips.str.zfill(5); ct=ct[~ct.state_abbr.isin(['AK','HI','PR'])]
    t=pd.read_csv(C+'county_model_table.csv',dtype={'fips':str}).set_index('fips')
    gd=pd.read_csv(G+'gadm_counties.csv'); st2=dict(zip(ct.state,ct.state_abbr))
    def norm(s):
        s=str(s).lower().replace('saint ','st ').replace('st. ','st ').replace('ste. ','ste ').replace('sainte ','ste ')
        s=re.sub(r' (county|parish|city and borough|borough|census area|municipality)$','',s); s=re.sub(r"[^a-z ]",'',s); return re.sub(r'\s+','',s)
    ct['key']=ct.state_abbr+'|'+ct.county.map(norm); gd['abb']=gd.state.map(st2); gd=gd.dropna(subset=['abb']).copy(); gd['key']=gd.abb+'|'+gd.county.map(norm)
    m=gd.merge(ct.loc[~ct.key.duplicated(keep=False),['key','fips']],on='key',how='left'); g2f=m.dropna(subset=['fips']).drop_duplicates('gid').set_index('gid').fips
    d=ct.set_index('fips')[['state_abbr']].copy(); d['bfro']=t.bfro.reindex(d.index).fillna(0); d['population_2020']=t.population_2020.reindex(d.index)
    def cnt(tag):
        f=pd.read_csv(G+'facet_%s.csv'%tag); f=f[f.gid.str.count(r'\.')==2]; f['fips']=f.gid.map(g2f); return f.dropna(subset=['fips']).groupby('fips').n.sum()
    for tag,col in [('inat_all','eff'),('bear','bear'),('cougar','cougar'),('coyote','coyote'),('deer','deer')]: d[col]=cnt(tag).reindex(d.index).fillna(0)
    print('rebuilt: counties',len(d),'matched units',len(g2f))
nob=['DE','IL','IN','IA','KS','NE','ND','SD']
top=lambda col:100*d[col].sort_values(ascending=False).head(int(len(d)*0.05)).sum()/d[col].sum()
sh=lambda col:100*d[d.state_abbr.isin(nob)][col].sum()/d[col].sum()
zero=lambda col:100*(d[col]==0).mean()
res={}
for col,lab in [('population_2020','People'),('eff','All iNaturalist records'),('bfro','Bigfoot reports'),('deer','White-tailed deer records'),('coyote','Coyote records'),('bear','Black bear records'),('cougar','Cougar records')]:
    res[lab]=dict(total=float(d[col].sum()),top5=float(top(col)),no_bear_states=float(sh(col)),zero_counties=float(zero(col)))
    print('%-28s total %12.0f | top 5%% of counties hold %5.1f%% | eight no-bear states hold %5.2f%% | counties with none %5.1f%%'%(lab,*res[lab].values()))
json.dump(res,open(G+'range_comparison.json','w'),indent=1)
