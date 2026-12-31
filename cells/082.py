# Download dated black bear records year by year and run the calendar and seasonal tests
# status: succeeded | started: 2026-12-31T05:39:35.511Z

import requests, json, os, time, numpy as np, pandas as pd, scipy.stats as st
C=os.environ['CS_WORKDIR']+'/.cache/'; G=C+'gbif/'; B='https://api.gbif.org/v1/'; S=requests.Session(); INAT='50c9509d-22c7-4a22-a47d-8c48425ef4a7'
def g(path,**p):
    for k in range(3):
        try:
            r=S.get(B+path,params=p,timeout=25)
            if r.status_code==200: return r.json()
            print('status',r.status_code,flush=True); time.sleep(2)
        except Exception as e: print('retry',type(e).__name__,flush=True); time.sleep(2)
    return None
fn=G+'points_bear.csv'
if not os.path.exists(fn):
    rows=[]; t0=time.time()
    for yr in range(2026,1989,-1):
        off=0
        while True:
            r=g('occurrence/search',taxonKey=2433407,country='US',datasetKey=INAT,hasCoordinate='true',year=yr,limit=300,offset=off)
            if r is None: print('gave up at',yr,off,flush=True); break
            for x in r['results']: rows.append(dict(lat=x.get('decimalLatitude'),lon=x.get('decimalLongitude'),date=x.get('eventDate'),year=x.get('year'),month=x.get('month'),day=x.get('day'),gid=((x.get('gadm') or {}).get('level2') or {}).get('gid'),unc=x.get('coordinateUncertaintyInMeters')))
            off+=300
            if r.get('endOfRecords') or not r['results']: break
        print(yr,len(rows),'%.0fs'%(time.time()-t0),flush=True)
        if time.time()-t0>1100: print('stopping for time at',yr); break
    pd.DataFrame(rows).to_csv(fn,index=False)
rng=np.random.default_rng(2029); OUT={}
for sp in ['bear','cougar']:
    p=pd.read_csv(G+'points_%s.csv'%sp); p['dt']=pd.to_datetime(p.date.astype(str).str[:10],errors='coerce'); p=p.dropna(subset=['dt','lat']); p['wd']=p.dt.dt.dayofweek; p['mo']=p.dt.dt.month; p['st']=p.gid.astype(str).str.extract(r'^(USA\.\d+)\.')[0]
    wd=p.wd.value_counts().sort_index(); chi=st.chisquare(wd.values); mo=p.mo.value_counts(normalize=True).sort_index()*100
    q=p[p.mo.isin([6,7,8,12,1,2])&p.st.notna()].copy(); q['s']=q.mo.isin([6,7,8]); yv=((q.lat-q.groupby('st').lat.transform('mean'))*69).values; s=q.s.values; o=yv[s].mean()-yv[~s].mean()
    nul=np.array([yv[k].mean()-yv[~k].mean() for k in (rng.permutation(s) for _ in range(2000))]); bs=[]
    for _ in range(1000):
        i=rng.integers(0,len(yv),len(yv)); bs.append(yv[i][s[i]].mean()-yv[i][~s[i]].mean())
    r=dict(n=int(len(p)),saturday=float(100*(p.wd==5).mean()),sunday=float(100*(p.wd==6).mean()),weekend=float(100*(p.wd>=5).mean()),p_weekday=float(chi.pvalue),peak_month=int(mo.idxmax()),peak_share=float(mo.max()),october=float(mo.get(10,0)),winter_share=float(mo.reindex([12,1,2]).sum()),shift=float(o),shift_lo=float(np.percentile(bs,2.5)),shift_hi=float(np.percentile(bs,97.5)),shift_p=float((np.abs(nul)>=abs(o)).mean()),shift_n=int(len(q)),winter_n=int((~s).sum()),years=[int(p.dt.dt.year.quantile(.05)),int(p.dt.dt.year.max())])
    print('%s: dated records %d (5th percentile year %d, latest %d) | Saturday %.1f%% | Sunday %.1f%% | Sat+Sun %.1f%% (weekday p %.2g) | peak month %d at %.1f%% | October %.1f%% | Dec-Feb %.1f%%'%(sp,r['n'],r['years'][0],r['years'][1],r['saturday'],r['sunday'],r['weekend'],r['p_weekday'],r['peak_month'],r['peak_share'],r['october'],r['winter_share']))
    print('   summer minus winter, miles north within states: %.1f (95%% %.1f to %.1f), p %.3f, records %d of which winter %d'%(o,r['shift_lo'],r['shift_hi'],r['shift_p'],r['shift_n'],r['winter_n'])); OUT[sp]=r
json.dump(OUT,open(G+'calendar_known.json','w'),indent=1)
