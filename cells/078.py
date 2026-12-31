# Build a rows table of the second-pass tests for the dashboard
# status: succeeded | started: 2026-12-31T05:25:04.469Z

import json, os
R='/home/claude/results/'; S=json.load(open(R+'second_pass_tests.json')); rows=[]
def add(group,label,value,expected,n,p,reading):
    rows.append(dict(id='sp-%02d'%(len(rows)+1),group=group,label=label,value=None if value is None else round(float(value),3),expected=None if expected is None else round(float(expected),3),n=None if n is None else int(n),p=None if p is None else float(p),reading=reading))
LAB={'decid':'Deciduous forest share','everg':'Evergreen forest share','mixed':'Mixed forest share','woodwet':'Woody wetlands share','marsh':'Open marsh share','water':'Open water share'}
for cl in ['Class A','Class B']:
    for k,l in LAB.items():
        v=S['class_split'][cl][k]; add('Land cover model by BFRO class',cl+': '+l,v[0],S['class_split']['All'][k][0],3100,v[3],'Reports multiply by this per standard deviation; expected column holds the same for all reports; 95%% interval %.2f to %.2f'%(v[1],v[2]))
for k,v in S['moran'].items(): add('Spatial autocorrelation',"Moran's I, "+k,v[0],0,3100,v[1],'Six nearest counties; p from 999 shuffles of counties')
for k,l in LAB.items():
    v=S['clustered'][k]; add('Land cover model, errors clustered by state',l,v[0],None,3100,v[3],'Same estimate as the main model; 95%% interval %.2f to %.2f; p without clustering %.2g'%(v[1],v[2],v[4]))
for k,v in S['persistence'].items():
    if 'filed' in k: continue
    add('Persistence, by how a burst is counted','Squares with reports in 4+ decades: '+k,v['observed'],v['expected'],v['cells'],min(v['p_low'],v['p_high']),'Quarter-degree squares with 5+ units; expected from 1,000 shuffles of decades within states; share of shuffles at or below observed %.3f, at or above %.3f'%(v['p_low'],v['p_high']))
for k,v in S['seasonal'].items(): add('Seasonal shift with intervals',k,v[0],0,v[4],v[3],'Miles that summer reports sit north of winter ones, within states; 95%% bootstrap interval %.1f to %.1f'%(v[1],v[2]))
d=S['drift']; add('Drift with intervals','North within states, miles per decade',d['miles_per_decade'],0,3911,None,'95%% bootstrap interval %.2f to %.2f; rank correlation %.3f (95%% %.3f to %.3f)'%(d['ci_miles'][0],d['ci_miles'][1],d['rho'],d['ci'][0],d['ci'][1]))
b=S['bears_ci']; add('Black bears','Rank correlation of state report ratio with bear numbers',0.172,0,44,0.264,'95%% interval %.2f to %.2f; smallest correlation detectable with 80%% power %.2f'%tuple(b))
for k,v in S['foxon'].items(): add('Black bears','Count model, '+k,v[0],1,44,v[3],'Reports multiply by this per 1,000 bears, with people and forest in the model; 95%% interval %.3f to %.3f'%(v[1],v[2]))
c=S['calendar_by_class']
for cl in ['A','B']:
    add('Calendar by BFRO class','Class %s: Saturday share, %%'%cl,c[cl]['saturday'],14.3,c[cl]['n'],c['p_weekday'] if cl=='A' else None,'Exact-dated reports; p tests weekday against class'); add('Calendar by BFRO class','Class %s: October share, %%'%cl,c[cl]['october'],8.5,c[cl]['n'],c['p_month'] if cl=='A' else None,'Exact-dated reports; p tests month against class')
for t in S['primary']: add('Primary tests, corrected across 12',t['test'],t['value'],None,None,t['p'],'After correction q = %.3g: %s'%(t['q'],'holds' if t['holds'] else 'not detected'))
add('Filing dates','Reports with event year before 1995, %',S['filing']['before1995'],None,3911,None,'BFRO opened its website and database in 1995, so these were filed years after the event; the file has no filing date')
meta=[{'label':'Purpose','value':'Tests added after independent review of the paper: class split, spatial check, persistence by burst, intervals for null results, bear count models and a short list of primary tests.'},{'label':'Inputs','value':'BFRO geocoded reports 1970 to 2021; county table; 2021 land cover shares (IPUMS NHGIS, not included); state table of Foxon (2024).'},{'label':'Note','value':'Model results only. No source rows are included.'}]
json.dump({'rows':rows,'meta':meta},open(R+'second_pass_rows.json','w')); print(len(rows)); print(rows[24]); print(rows[-1])
dm=json.load(open(R+'demographic_tests.json')); cs=json.load(open(R+'census_tests.json'))
rr=[dict(r,id='ers-'+str(r['id'])) for r in dm['rows']]+[dict(r,id='cen-'+str(r['id'])) for r in cs['rows']]
json.dump({'rows':rr,'meta':[{'label':'Inputs','value':'USDA Economic Research Service county education file; county time series tables from IPUMS NHGIS (not included); county land cover model.'},{'label':'Note','value':'Exploratory and uncorrected. Model results only.'}]},open(R+'demographics_rows.json','w')); print(len(rr), sorted(set(r['group'] for r in rr)))
