# Parse the North Carolina bear harvest tables and finish the county comparison
# status: succeeded

assert 'rows' in globals() and 'mo' in globals() and len(rows)==8, len(rows)
def parse(fn,zone):
    t=pdfium.PdfDocument(fn)[0].get_textpage().get_text_range(); out={}; bad=[]
    for ln in t.replace('\r','').split('\n'):
        tok=ln.replace(',','').split()
        if len(tok)<33: continue
        isnum=lambda x: x.isdigit() or x.lower() in('n/s','ns')
        k=next((i for i,x in enumerate(tok) if isnum(x)),None)
        if k is None or k==0: continue
        name=' '.join(tok[:k]); vals=[x for x in tok[k:] if not x.endswith('%') and x.lower()!='n/a']
        if name.lower().startswith(('county','total','cbmu','mbmu','%','harvest')): continue
        if zone and len(vals)==32: vals=vals[1:]
        if len(vals)!=31: bad.append((name,len(vals))); continue
        yr=[0 if not v.isdigit() else int(v) for v in vals[:30]]; tot=int(vals[30])
        if sum(yr)!=tot: bad.append((name,sum(yr),tot)); continue
        out[name]=yr
    print('   ',os.path.basename(fn),'parsed',len(out),'| skipped',bad); return pd.DataFrame(out,index=range(1996,2026)).T
h=pd.concat([parse(A+'nc_5270.pdf',True),parse(A+'nc_5271.pdf',False)]); print('counties parsed',len(h),'| harvest 1996-2025',int(h.values.sum()),'(agency totals: coastal 54,020 + mountain 33,109 = 87,129)')
nc=d[d.state_abbr=='NC'].copy(); h.index=['NC|'+norm(x) for x in h.index]; print('names not matched:',sorted(set(h.index)-set(nc.key)))
h=h.groupby(level=0).sum(); nc['harvest']=nc.key.map(h.sum(1)).fillna(0); nc['harvest15']=nc.key.map(h.loc[:,2015:2025].sum(1)).fillna(0)
fb=pd.read_csv(G+'facet_bear.csv'); fb=fb[fb.gid.str.count(r'\.')==2]; g=gd[gd.state=='North Carolina'].copy(); g['key']='NC|'+g.county.map(norm); fb=fb.merge(g[['gid','key']],on='gid'); nc['inat_bear']=nc.key.map(fb.groupby('key').n.sum()).fillna(0)
print('NC counties',len(nc),'| with harvest',int((nc.harvest>0).sum()),'| iNaturalist bear records',int(nc.inat_bear.sum()),'| Bigfoot reports',int(nc.bfro.sum()))
r=st.spearmanr(nc.harvest15,nc.inat_bear); print('bear harvest 2015-2025 vs iNaturalist bear records by county: rho %.3f (p %.3g)'%(r[0],r[1])); add('North Carolina: bear harvest by county','iNaturalist bear records against harvest 2015 to 2025',r[0],0,len(nc),r[1],'Rank correlation across counties; checks the photo-platform bear records against the agency count (%d harvested bears, %d records)'%(nc.harvest15.sum(),nc.inat_bear.sum()))
Z=[nc.population_2020,nc.land_area_sqmi,nc.forest]
for a,b,l in [('bfro','harvest','Bigfoot reports against bear harvest 1996 to 2025'),('bfro','inat_bear','Bigfoot reports against iNaturalist bear records')]:
    r0=st.spearmanr(nc[a],nc[b]); r1=partial(nc[a].values,nc[b].values,Z); print('%s: raw rho %.3f (p %.3g); after population, land and forest %.3f (p %.3g)'%(l,r0[0],r0[1],r1[0],r1[1])); add('North Carolina: bear harvest by county',l,r1[0],r0[0],len(nc),r1[1],'Rank correlation after population, land and forest; expected column holds the raw correlation')
zb=nc.harvest==0; print('counties with no bear harvest in 30 years: %d; they hold %.1f%% of NC Bigfoot reports and %.1f%% of NC people'%(zb.sum(),100*nc.bfro[zb].sum()/nc.bfro.sum(),100*nc.population_2020[zb].sum()/nc.population_2020.sum()))
add('North Carolina: bear harvest by county','Share of Bigfoot reports in counties with no bear harvest, %',100*nc.bfro[zb].sum()/nc.bfro.sum(),100*nc.population_2020[zb].sum()/nc.population_2020.sum(),int(zb.sum()),None,'Expected column holds the share of North Carolina people in those counties; n is the number of such counties. Piedmont unit counties (743 bears, under 1% of the harvest) are counted as none')
for col,lab in [('bfro','Bigfoot reports'),('harvest','Bear harvest')]:
    X=sm.add_constant(pd.DataFrame({'pop':z(np.log(nc.population_2020)),'land':z(np.log(nc.land_area_sqmi)),'forest':z(np.sqrt(nc.forest))}))
    try:
        p0=sm.Poisson(nc[col],X).fit(disp=0); mm=sm.NegativeBinomial(nc[col],X).fit(start_params=np.r_[p0.params.values,0.5],method='bfgs',maxiter=2000,disp=0); ci=mm.conf_int()
        for v,vl in [('pop','Population (log)'),('forest','Forest share')]:
            print('   %-18s %-18s %.2f (%.2f to %.2f) p %.3g'%(lab,vl,np.exp(mm.params[v]),np.exp(ci.loc[v,0]),np.exp(ci.loc[v,1]),mm.pvalues[v])); add('North Carolina county model',lab+': '+vl,np.exp(mm.params[v]),1,len(nc),mm.pvalues[v],'Records multiply by this per standard deviation, with population, land area and forest share in the model; 95%% interval %.2f to %.2f'%(np.exp(ci.loc[v,0]),np.exp(ci.loc[v,1])))
    except Exception as e: print(lab,'model failed',type(e).__name__)
meta=[{'label':'Purpose','value':'Agency records of known animals set beside Bigfoot reports: confirmed mountain lions in Missouri and bear harvest by county in North Carolina.'},{'label':'Inputs','value':'Missouri Department of Conservation, Confirmed Mountain Lion Sightings map service (read 2026-12-31); North Carolina Wildlife Resources Commission, Coastal and Mountain Bear Harvest 1996-2025 tables; BFRO reports 1970 to 2021; iNaturalist bear records through GBIF.'},{'label':'Note','value':'Model results and county-level comparisons only. Piedmont unit harvest by county was not in the tables read.'}]
json.dump({'rows':rows,'meta':meta},open(R+'agency_tests.json','w')); print(len(rows),'rows saved')
