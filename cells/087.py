# Read the layer description and all records of Missouri confirmed mountain lion sightings
# status: succeeded

import requests, json, os, pandas as pd
G=os.environ['CS_WORKDIR']+'/.cache/agency/'; os.makedirs(G,exist_ok=True)
U='https://gisblue.mdc.mo.gov/arcgis/rest/services/Terrestrial/MO_Mountain_Lion_Sightings/MapServer/0'
r=requests.get(U,params={'f':'json'},timeout=60); print(r.status_code); m=r.json()
print(m.get('name'),'|',m.get('geometryType'),'| maxRecordCount',m.get('maxRecordCount')); print([(f['name'],f['type'].replace('esriFieldType','')) for f in m.get('fields',[])])
print((m.get('description') or '')[:900]); print('copyright:',m.get('copyrightText'))
q=requests.get(U+'/query',params={'where':'1=1','outFields':'*','outSR':4326,'f':'json'},timeout=90).json()
feats=q.get('features',[]); print('records',len(feats),'exceeded',q.get('exceededTransferLimit'))
rows=[dict(f['attributes'],lon=(f.get('geometry') or {}).get('x'),lat=(f.get('geometry') or {}).get('y')) for f in feats]
d=pd.DataFrame(rows); d.to_csv(G+'mo_mountain_lion_confirmed.csv',index=False); json.dump(m,open(G+'mo_layer_meta.json','w'))
pd.set_option('display.width',250); pd.set_option('display.max_colwidth',70); print(d.head(4).T.to_string()[:2500]); print(d.describe(include='all').T.iloc[:,:4].to_string()[:1800])
