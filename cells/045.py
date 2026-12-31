# Count every case on the NAWAC public list and compare with the copy the paper used
# status: succeeded | started: 2026-12-31T04:07:41.035Z

import re, html, collections
t = open('/home/claude/nawac/live/data.html', encoding='utf-8', errors='replace').read()
rows = re.findall(r'<tr[^>]*>(.*?)</tr>', t, flags=re.S)
print('table rows:', len(rows), '| tables:', len(re.findall(r'<table', t)))
cells = [[html.unescape(re.sub(r'<[^>]+>', '', c)).strip() for c in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', r, flags=re.S)] for r in rows]
print('header:', cells[0]); print('row 1:', cells[1]); print('row 2:', cells[2]); print('last:', cells[-1])
print('cells per row:', collections.Counter(len(c) for c in cells))
ids_live = [c[0] for c in cells[1:] if c and re.fullmatch(r'\d{8}', c[0])]
odd = [c[:3] for c in cells[1:] if not (c and re.fullmatch(r'\d{8}', c[0]))]
print('rows with an 8-digit id:', len(ids_live), 'unique:', len(set(ids_live)), '| other rows:', len(odd), odd[:5])
ours = set(re.findall(r'\b\d{8}\b', open('/home/claude/nawac/rows.txt').read()))
live = set(ids_live)
print('ours:', len(ours), '| live:', len(live), '| both:', len(ours & live), '| live only:', len(live - ours), '| ours only:', len(ours - live))
print('live only:', sorted(live - ours)); print('ours only:', sorted(ours - live)[:40])

