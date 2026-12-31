# Refit the section 4.1 forest model with state-clustered errors, correct the twelve primary tests again and save third_pass_tests
# status: succeeded

assert len(rows)==60 and rows[-1]['group'].startswith('Agency'), (len(rows), rows[-1]['group'])
print([ (r['id'],r['label'][:50]) for r in rows[53:]])
print('== 8. County forest model of section 4.1 with errors clustered by state')
ns={}; src=open(C+'county_forest.py').read(); head=src.split('def add(')[0]; sys.argv=['county_forest.py','/tmp/unused.json',C.rstrip('/')]; exec(head,ns)
d2,X0,FO,FE=ns['d'],ns['X0'],ns['FO'],ns['FE']; Xf=pd.concat([X0,FO,FE],axis=1); Xf=sm.add_constant(Xf.loc[:,Xf.std()>0])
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
