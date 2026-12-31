# Probe the GBIF occurrence service for bear, cougar and county-level counts
# status: succeeded | started: 2026-12-31T05:28:33.530Z

import requests, json
B='https://api.gbif.org/v1/'
def g(path,**p):
    r=requests.get(B+path,params=p,timeout=40); print(r.status_code,r.url[:150]); 
    return r.json() if r.status_code==200 else r.text[:300]
for name in ['Ursus americanus','Puma concolor']:
    m=g('species/match',name=name); print(name,m.get('usageKey'),m.get('rank'),m.get('matchType'))
INAT='50c9509d-22c7-4a22-a47d-8c48425ef4a7'
d=g('dataset/'+INAT); print(d.get('title') if isinstance(d,dict) else d)
for key in [2433407,2435099]:
    r=g('occurrence/search',taxonKey=key,country='US',hasCoordinate='true',basisOfRecord='HUMAN_OBSERVATION',limit=1,facet='datasetKey',facetLimit=5)
    print(key,'count',r.get('count'),[(f['name'],f['count']) for f in r['facets'][0]['counts']] if r.get('facets') else None)
    if r.get('results'):
        x=r['results'][0]; print({k:x.get(k) for k in ['decimalLatitude','decimalLongitude','eventDate','year','month','day','stateProvince','county','gadm','datasetKey','coordinateUncertaintyInMeters']})
r=g('occurrence/search',datasetKey=INAT,country='US',limit=0,facet='gadmGid',facetLimit=10); print(r.get('count'), r.get('facets'))
r=g('geocode/gadm/USA.24_1/subdivisions',limit=5); print(str(r)[:500])
