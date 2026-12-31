# Agency intervals and winter share; stopped at the forest model
# status: failed

assert 'fitc' in globals() and 'leff' in d.columns and len(rows)==53, len(rows)
import pypdfium2 as pdfium
print('== 6. Winter share of reports and records')
B['dt']=pd.to_datetime(B.date,errors='coerce'); Bd=B.dropna(subset=['dt']); wn=Bd.dt.dt.month.isin([12,1,2]); nb=['WA','OR','ID','MT','MN','WI','MI','NY','VT','NH','ME','ND','SD','WY']
print('   BFRO seasons field:',B.season.value_counts().to_dict())
sw=(B.season=='Winter'); kn=B.season.isin(['Winter','Spring','Summer','Fall']); print('   Bigfoot reports with a season %d; winter %.1f%% (by date field: %d dated, Dec-Feb %.1f%%)'%(kn.sum(),100*sw[kn].mean(),len(Bd),100*wn.mean()))
st_abb=dict(zip(ct.state,ct.state_abbr)); B['ab']=B.state.map(st_abb); nk=kn&B.ab.isin(nb); print('   northern-tier states (%s): %d reports with a season, winter %.1f%%'%(', '.join(nb),nk.sum(),100*sw[nk].mean()))
pb=p.copy(); print('   black bear records Dec-Feb: %.1f%% of %d dated records'%(100*pb.mo.isin([12,1,2]).mean(),len(pb)))
bw=st.binomtest(int(sw[kn].sum()),int(kn.sum())).proportion_ci(); add('Winter share','Bigfoot reports in winter, %',100*sw[kn].mean(),100*pb.mo.isin([12,1,2]).mean(),int(kn.sum()),None,'BFRO season field; 95%% interval %.1f to %.1f; expected column holds the December to February share of %d dated black bear records; northern-tier states %.1f%% of %d reports'%(100*bw.low,100*bw.high,len(pb),100*sw[nk].mean(),nk.sum()))
print('\n== 7. Agency comparisons with intervals')
def partial(x,y,Zs):
    Rk=st.rankdata; Zr=np.c_[np.ones(len(x)),*[Rk(q) for q in Zs]]; rx=Rk(x)-Zr@np.linalg.lstsq(Zr,Rk(x),rcond=None)[0]; ry=Rk(y)-Zr@np.linalg.lstsq(Zr,Rk(y),rcond=None)[0]
    r=np.corrcoef(rx,ry)[0,1]; df=len(x)-2-len(Zs); return r,2*st.t.sf(abs(r*np.sqrt(df/(1-r*r))),df)
def det(n,k=0): return np.tanh((1.96+0.8416)/np.sqrt(n-3-k))
m=pd.read_csv(A+'mo_mountain_lion_confirmed.csv'); m['dt']=pd.to_datetime(m.Sighting_Date,unit='ms'); m['key']='MO|'+m.County.map(norm); mo=d[d.state_abbr=='MO'].copy(); mo['cougar']=mo.key.map(m.groupby('key').size()).fillna(0)
r0,p0=st.spearmanr(mo.bfro,mo.cougar); r1,p1=partial(mo.bfro.values,mo.cougar.values,[mo.population_2020,mo.land_area_sqmi,mo.forest]); l0=fci(r0,len(mo)); l1=fci(r1,len(mo)-3)
print('   Missouri (%d counties): raw %.3f (%.2f to %.2f) p %.3f; adjusted %.3f (%.2f to %.2f) p %.2f; smallest correlation detectable with 80%% power %.2f'%(len(mo),r0,*l0,p0,r1,*l1,p1,det(len(mo),3)))
add('Agency records with intervals','Missouri: Bigfoot reports against confirmed mountain lions, adjusted',r1,r0,len(mo),p1,'Rank correlation after population, land and forest, 95%% interval %.2f to %.2f; expected column is the raw correlation (%.2f to %.2f, p %.2f); smallest correlation detectable with 80%% power %.2f'%(*l1,*l0,p0,det(len(mo),3)))
wd=m.dt.dt.dayofweek; sc=st.binomtest(int((wd==5).sum()),len(m)).proportion_ci(); print('   Missouri Saturday share %.1f%% (95%% %.1f to %.1f) of %d'%(100*(wd==5).mean(),100*sc.low,100*sc.high,len(m)))
add('Agency records with intervals','Missouri: Saturday share of confirmed mountain lion dates, %',100*(wd==5).mean(),14.3,len(m),None,'95%% interval %.1f to %.1f, which includes both an even week (14.3%%) and the Bigfoot share (24.2%%)'%(100*sc.low,100*sc.high))
def parse(fn,zone):
    t=pdfium.PdfDocument(fn)[0].get_textpage().get_text_range(); out={}
    for ln in t.replace('\r','').split('\n'):
        tok=ln.replace(',','').split()
        if len(tok)<33: continue
        isnum=lambda x: x.isdigit() or x.lower() in('n/s','ns'); k=next((i for i,x in enumerate(tok) if isnum(x)),None)
        if k is None or k==0: continue
        name=' '.join(tok[:k]); vals=[x for x in tok[k:] if not x.endswith('%') and x.lower()!='n/a']
        if name.lower().startswith(('county','total','cbmu','mbmu','%','harvest')): continue
        if zone and len(vals)==32: vals=vals[1:]
        if len(vals)!=31: continue
        yr=[0 if not v.isdigit() else int(v) for v in vals[:30]]
        if sum(yr)==int(vals[30]): out[name]=yr
    return pd.DataFrame(out,index=range(1996,2026)).T
h=pd.concat([parse(A+'nc_5270.pdf',True),parse(A+'nc_5271.pdf',False)]); h.index=['NC|'+norm(x) for x in h.index]; h=h.groupby(level=0).sum()
nc=d[d.state_abbr=='NC'].copy(); nc['inunit']=nc.key.isin(h.index); nc['harvest']=nc.key.map(h.sum(1)).fillna(0); nc['harvest15']=nc.key.map(h.loc[:,2015:2025].sum(1)).fillna(0)
print('   North Carolina: %d counties in the two unit tables, %d of them with harvest above zero; %d counties not in the tables'%(nc.inunit.sum(),(nc.inunit&(nc.harvest>0)).sum(),(~nc.inunit).sum()))
u=nc[nc.inunit]; Zu=[u.population_2020,u.land_area_sqmi,u.forest]
for a,b,l in [('bear','harvest15','iNaturalist bear records against harvest 2015 to 2025'),('bear','harvest','iNaturalist bear records against harvest 1996 to 2025')]:
    ra=st.spearmanr(nc[a],nc[b]); ru=st.spearmanr(u[a],u[b]); lu=fci(ru[0],len(u)); print('   %s: all 100 counties %.2f; the %d counties in the tables only %.2f (%.2f to %.2f) p %.2g'%(l,ra[0],len(u),ru[0],*lu,ru[1]))
    add('Agency records with intervals','North Carolina: '+l+', counties in the harvest tables only',ru[0],ra[0],len(u),ru[1],'Rank correlation, 95%% interval %.2f to %.2f; expected column holds the value across all 100 counties with unread counties scored zero'%lu)
ra=partial(nc.bfro.values,nc.harvest.values,[nc.population_2020,nc.land_area_sqmi,nc.forest]); ru=partial(u.bfro.values,u.harvest.values,Zu); lu=fci(ru[0],len(u)-3); la=fci(ra[0],len(nc)-3)
print('   Bigfoot against harvest 1996-2025, adjusted: all 100 counties %.2f (%.2f to %.2f) p %.2f; table counties only %.2f (%.2f to %.2f) p %.2f; detectable with 80%% power %.2f and %.2f'%(ra[0],*la,ra[1],ru[0],*lu,ru[1],det(len(nc),3),det(len(u),3)))
add('Agency records with intervals','North Carolina: Bigfoot reports against bear harvest 1996 to 2025, adjusted, counties in the harvest tables only',ru[0],ra[0],len(u),ru[1],'95%% interval %.2f to %.2f; expected column is the value across all 100 counties (%.2f to %.2f, p %.2f); smallest correlation detectable with 80%% power %.2f'%(*lu,*la,ra[1],det(len(u),3)))
for lab,g in [('in the harvest tables',nc[nc.inunit]),('not in the tables',nc[~nc.inunit])]: print('   counties %s: %d, Bigfoot reports %d, people %.2f million, reports per 100,000 people %.2f, mean forest share %.0f%%'%(lab,len(g),g.bfro.sum(),g.population_2020.sum()/1e6,1e5*g.bfro.sum()/g.population_2020.sum(),g.forest.mean()))
g1,g0=nc[nc.inunit],nc[~nc.inunit]; add('Agency records with intervals','North Carolina: Bigfoot reports per 100,000 people, counties in the harvest tables',1e5*g1.bfro.sum()/g1.population_2020.sum(),1e5*g0.bfro.sum()/g0.population_2020.sum(),len(g1),None,'Expected column holds the rate in the %d counties not in the tables; %d and %d reports'%(len(g0),g1.bfro.sum(),g0.bfro.sum()))
print('\n== 8. County forest model of section 4.1 with errors clustered by state')
ns={}; src=open(C+'county_forest.py').read(); head=src.split('def add(')[0]; sys.argv=['county_forest.py',C.rstrip('/'),'/tmp/unused.json']; exec(head,ns)
d2,X0,FO,FE=ns['d'],ns['X0'],ns['FO'],ns['FE']; Xf=sm.add_constant(pd.concat([X0,FO,FE],axis=1)); Xf=Xf.loc[:,Xf.std()>0].assign(const=1.0) if 'const' not in Xf.loc[:,Xf.std()>0] else Xf.loc[:,Xf.std()>0]
mu=sm.NegativeBinomial(d2.bfro,Xf).fit(disp=0,maxiter=500,method='bfgs'); mc=sm.NegativeBinomial(d2.bfro,Xf).fit(disp=0,maxiter=500,method='bfgs',cov_type='cluster',cov_kwds={'groups':pd.factorize(d2.state_abbr)[0]})
P={}
for v in ['Population (log)','Forest share of county']:
    ci=np.exp(mc.conf_int().loc[v]); cu=np.exp(mu.conf_int().loc[v]); P[v]=mc.pvalues[v]; print('   %-26s %.3f clustered %.2f to %.2f p %.2g | unclustered %.2f to %.2f p %.2g | counties %d'%(v,np.exp(mc.params[v]),*ci,mc.pvalues[v],*cu,mu.pvalues[v],len(d2)))
    add('County forest model (section 4.1), errors clustered by state',v,np.exp(mc.params[v]),None,len(d2),mc.pvalues[v],'95%% interval %.2f to %.2f clustered by state; %.2f to %.2f and p %.2g without clustering'%(*ci,*cu,mu.pvalues[v]))
print('\n== 9. Twelve primary tests, corrected again with clustered p-values for the four county-model tests')
prim=[('Forest share and county reports',P['Forest share of county']),('Population and county reports',P['Population (log)']),('Woody wetlands and county reports',4.611495071529404e-05),('Open water and county reports',3.391558205756314e-05),
 ('Reports nearer to major roads than random points',2.8e-26),('Seasonal north-south shift',0.759),('Drift north within states',0.106),('Reports cluster in time within map squares',0.009),
 ('Day of week differs from even',2.5e-48),('Moon phase differs from even',0.319),('BFRO and NAWAC county agreement, duplicates removed',5.7e-28),('State report rate and black bear numbers',0.264)]
qv=multipletests([x[1] for x in prim],method='fdr_bh')[1]
for (l,pv),qq in zip(prim,qv): print('   %-55s p %.3g  q %.3g  %s'%(l,pv,qq,'below 0.05' if qq<0.05 else 'not detected')); add('Primary tests, corrected across 12, clustered p where a county model',l,None,None,None,pv,'After correction q = %.3g: %s'%(qq,'below 0.05' if qq<0.05 else 'not detected'))
meta=[{'label':'Purpose','value':'Reruns after the second independent review: known-animal models on the same counties with observer effort and state-clustered errors, all pair correlations, a thinned seasonal test, intervals for the agency comparisons, clustered intervals for the headline models and the primary tests corrected again.'},{'label':'Inputs','value':'BFRO reports 1970 to 2021; county table; 2021 land cover shares (IPUMS NHGIS, not included); iNaturalist records through GBIF (not included); Missouri Department of Conservation confirmed mountain lion records; North Carolina Wildlife Resources Commission bear harvest tables.'},{'label':'Note','value':'Model results only. No source rows are included.'}]
json.dump({'rows':rows,'meta':meta},open(R+'third_pass_tests.json','w')); print(len(rows),'rows saved')
