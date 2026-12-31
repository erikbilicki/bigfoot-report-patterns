# Download black bear and cougar records, county names and county observation totals from GBIF
# status: cancelled | started: 2026-12-31T05:29:09.562Z

import requests, json, os, time, pandas as pd
C=os.environ['CS_WORKDIR']+'/.cache/gbif/'; os.makedirs(C,exist_ok=True)
B='https://api.gbif.org/v1/'; S=requests.Session()
def g(path,**p):
    for k in range(4):
        try:
            r=S.get(B+path,params=p,timeout=60)
            if r.status_code==200: return r.json()
            print('status',r.status_code,path,str(p)[:80]); time.sleep(3)
        except Exception as e: print('retry',type(e).__name__); time.sleep(3)
    raise RuntimeError('failed '+path)
INAT='50c9509d-22c7-4a22-a47d-8c48425ef4a7'
d=g('dataset/'+INAT); json.dump({k:d.get(k) for k in ['title','doi','license','modified','citation']},open(C+'inat_dataset.json','w')); print({k:d.get(k) for k in ['title','doi','license','modified']}, (d.get('citation') or {}).get('text'))
# county names
if not os.path.exists(C+'gadm_counties.csv'):
    def subs(gid):
        out=[]; off=0
        while True:
            r=g('geocode/gadm/%s/subdivisions'%gid,limit=300,offset=off); r=r if isinstance(r,list) else r.get('results',[])
            out+=r
            if len(r)<300: break
            off+=300
        return out
    states=subs('USA'); rows=[]
    for s in states:
        for x in subs(s['id']): rows.append(dict(gid=x['id'],county=x['name'],state=s['name'],type=';'.join(x.get('englishType') or [])))
    pd.DataFrame(rows).to_csv(C+'gadm_counties.csv',index=False)
gd=pd.read_csv(C+'gadm_counties.csv'); print('GADM level-2 units',len(gd),'states',gd.state.nunique())
# facet counts by GADM unit
def facet(tag,**p):
    fn=C+'facet_%s.csv'%tag
    if os.path.exists(fn): return pd.read_csv(fn)
    out=[]; off=0
    while True:
        r=g('occurrence/search',country='US',limit=0,facet='gadmGid',facetLimit=1000,facetOffset=off,**p); cs=r['facets'][0]['counts']; out+=cs
        if len(cs)<1000: break
        off+=1000
    f=pd.DataFrame(out).rename(columns={'name':'gid','count':'n'}); f.to_csv(fn,index=False); print(tag,'total',r['count'],'units',len(f)); return f
eff=facet('inat_all',datasetKey=INAT); bear=facet('bear',taxonKey=2433407,datasetKey=INAT); coug=facet('cougar',taxonKey=2435099,datasetKey=INAT)
eff21=facet('inat_to2021',datasetKey=INAT,year='2008,2021')
# point records with dates
def points(tag,key):
    fn=C+'points_%s.csv'%tag
    if os.path.exists(fn): return pd.read_csv(fn)
    rows=[]; off=0
    while True:
        r=g('occurrence/search',taxonKey=key,country='US',datasetKey=INAT,hasCoordinate='true',limit=300,offset=off)
        for x in r['results']: rows.append(dict(lat=x.get('decimalLatitude'),lon=x.get('decimalLongitude'),date=x.get('eventDate'),year=x.get('year'),month=x.get('month'),day=x.get('day'),gid=((x.get('gadm') or {}).get('level2') or {}).get('gid'),unc=x.get('coordinateUncertaintyInMeters')))
        off+=300
        if r.get('endOfRecords') or not r['results'] or off>=100000: break
    f=pd.DataFrame(rows); f.to_csv(fn,index=False); return f
pc=points('cougar',2435099); print('cougar points',len(pc)); pb=points('bear',2433407); print('bear points',len(pb))
print(pb.head(3).to_string()); print('years',pb.year.min(),pb.year.max(), 'share with uncertainty over 10 km: bear %.1f%% cougar %.1f%%'%(100*(pb.unc>10000).mean(),100*(pc.unc>10000).mean()))
