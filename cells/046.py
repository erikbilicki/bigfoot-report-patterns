# List the year, state and county of the 41 NAWAC cases missing from the paper's copy
# status: succeeded | started: 2026-12-31T04:07:50.772Z

assert 'cells' in globals() and 'ours' in globals(), 'kernel was reset'
import collections
miss = [c for c in cells[1:] if c[0] not in ours and c[0] != 'Case']
for c in sorted(miss, key=lambda c: c[1]): print(c[0], c[1], c[2], c[3], c[4], '|', c[5][:60])
yrs = collections.Counter(int(c[1]) if c[1].isdigit() else -1 for c in miss)
print('missing dated 2020 or earlier:', sum(v for k, v in yrs.items() if 0 < k <= 2020), '| 2021 or later:', sum(v for k, v in yrs.items() if k > 2020), '| undated:', yrs.get(-1, 0))
allyr = [int(c[1]) for c in cells[1:] if c[1].isdigit()]
print('live list: cases dated 2020 or earlier', sum(y <= 2020 for y in allyr), '| 2021 or later', sum(y > 2020 for y in allyr), '| states', collections.Counter(c[3] for c in cells[1:] if c[0] != 'Case').most_common(8))

