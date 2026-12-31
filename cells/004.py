# Explore space-time clustering settings on the BFRO reports
# status: succeeded | started: 2026-12-30T23:50:27.972Z

import pandas as pd, numpy as np, os, json
from scipy.spatial import cKDTree
bf = pd.read_csv('/home/claude/build/bfro_sightings.csv')
d = bf[bf.year>=1970].reset_index(drop=True)
R=6371.0
lat=np.radians(d.lat.values); lon=np.radians(d.lon.values)
xyz=np.c_[np.cos(lat)*np.cos(lon), np.cos(lat)*np.sin(lon), np.sin(lat)]
t=pd.to_datetime(d.date).map(pd.Timestamp.toordinal).values.astype(float)
tree=cKDTree(xyz)
def spairs(km): return tree.query_pairs(2*np.sin(km/(2*R)), output_type='ndarray')
def stdbscan(pairs, tt, days, minpts):
    ok = np.abs(tt[pairs[:,0]]-tt[pairs[:,1]])<=days
    e = pairs[ok]; n=len(tt)
    deg = np.bincount(e.ravel(), minlength=n)+1
    core = deg>=minpts
    parent=np.arange(n)
    def find(a):
        while parent[a]!=a:
            parent[a]=parent[parent[a]]; a=parent[a]
        return a
    for a,b in e[core[e[:,0]]&core[e[:,1]]]:
        ra,rb=find(a),find(b)
        if ra!=rb: parent[ra]=rb
    lab=np.full(n,-1)
    for i in np.where(core)[0]: lab[i]=find(i)
    for a,b in e:
        if core[a] and not core[b] and lab[b]<0: lab[b]=lab[a]
        if core[b] and not core[a] and lab[a]<0: lab[a]=lab[b]
    return lab, len(e)
for km in (20,30,50):
    P=spairs(km)
    for days in (365,730):
        lab,ne=stdbscan(P,t,days,4)
        s=pd.Series(lab[lab>=0]).value_counts()
        print(km,'km',days,'d: spatial pairs',len(P),'ST pairs',ne,'clusters',len(s),'in clusters',int((lab>=0).sum()),'sizes',s.head(6).tolist())

