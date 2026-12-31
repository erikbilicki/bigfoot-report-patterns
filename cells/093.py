# List saved inputs and earlier result rows needed for the review reruns
# status: failed

import os, json, glob
C=os.environ['CS_WORKDIR']+'/.cache/'; R='/home/claude/results/'
print(sorted(os.listdir(C))[:80]); print(sorted(os.listdir(C+'gbif'))); print(sorted(os.listdir(C+'agency')))
def rows(f): return json.load(open(R+f))['rows']
for r in rows('known_animal_tests.json'): print(r['id'],'|',r['group'],'|',r['label'],'|',r['value'],r['expected'],r['n'],r['p'],'|',str(r['reading'])[:90])
print('---calendar moon')
for r in rows('calendar_tests.json'):
    if 'oon' in r['group']+r['label']: print(r['id'],'|',r['group'],'|',r['label'],'|',r['value'],r['expected'],r['n'],r['p'],'|',str(r['reading'])[:120])
print('---second pass clustered / bear')
for f in ['second_pass_tests.json','second_pass_rows.json']:
    for r in rows(f):
        s=r['group']+r['label']
        if any(k in s.lower() for k in ['cluster','bear','primary','persist']): print(f[:14],r['id'],'|',r['group'],'|',r['label'],'|',r['value'],r['expected'],r['n'],r['p'],'|',str(r['reading'])[:110])
